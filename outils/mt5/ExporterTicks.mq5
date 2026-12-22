//+------------------------------------------------------------------+
//|                                                ExporterTicks.mq5 |
//|  ScalpIA - export de tous les ticks que le courtier garde        |
//|                                                                  |
//|  SCRIPT a lancer dans le MT5 Fusion connecte. Il LIT seulement : |
//|  aucun ordre n'est passe. Il ecrit dans                          |
//|     MQL5\Files\ScalpIA_ticks\<SYMBOLE>\                          |
//|       <SYMBOLE>_<AAAA>_<MM>.csv       un fichier par mois UTC    |
//|       <SYMBOLE>_<AAAA>_<MM>_etat.txt  etat et regle du mois      |
//|       <SYMBOLE>_info.json             compte rendu               |
//|                                                                  |
//|  Colonnes du CSV (separateur virgule, une ligne d'en-tete) :     |
//|     temps_ms_utc,temps_ms_serveur,bid,ask,drapeaux               |
//|  temps_ms_serveur : temps donne par MT5, sans aucun changement   |
//|                     (exact) ;                                    |
//|  temps_ms_utc     : temps_ms_serveur moins le decalage du serveur|
//|                     (calcule avec la regle ecrite dans           |
//|                     _info.json ; faux si la regle est fausse) ;  |
//|  drapeaux         : MqlTick.flags (2 bid, 4 ask, 8 dernier prix, |
//|                     16 volume, 32 achat, 64 vente).              |
//|                                                                  |
//|  Reprise : relancer le script. Un mois complet (d'apres _etat,   |
//|  meme regle, bonne taille) n'est pas refait ; le mois en cours et|
//|  les mois incomplets le sont. Un mois ou des jours de semaine    |
//|  sont sans aucun tick (jour ferie, ou ticks pas encore recus) est|
//|  redemande aux executions suivantes, ESSAIS_TROUS fois au plus.  |
//|                                                                  |
//|  Format exact : docs/recherche/outils_mt5_proprietaire.md        |
//|  Lecteur      : outils/mt5/importer_ticks_mt5.py                 |
//+------------------------------------------------------------------+
#property copyright "ScalpIA"
#property version   "1.01"
#property description "Exporte les ticks gardes par le courtier, un fichier CSV par mois."
#property description "Ne passe AUCUN ordre. N'ecrit aucun renseignement sur le compte."
#property script_show_inputs

//--- regle de decalage entre l'heure du serveur et l'heure UTC
enum ENUM_REGLE_HEURE
  {
   REGLE_AUTO,            // Choisie d'apres l'horloge du terminal
   REGLE_NEW_YORK_7,      // New York + 7 h (UTC+2 / UTC+3, dates americaines)
   REGLE_EUROPE_EST,      // UTC+2 / UTC+3, dates europeennes
   REGLE_FIXE             // Decalage fixe (parametre suivant)
  };

input string   InpSymbole      = "";               // Symbole (vide = celui du graphique)
input datetime InpDebut        = 0;                // Date de debut, UTC (1970 = le plus ancien tick)
input datetime InpFin          = 0;                // Date de fin, UTC, exclue (1970 = maintenant)
input ENUM_REGLE_HEURE InpRegle = REGLE_AUTO;      // Regle heure serveur -> UTC
input int      InpDecalageFixe = 7200;             // Decalage fixe en secondes (si regle fixe)
input bool     InpToutRefaire  = false;            // Refaire aussi les mois deja termines
input int      InpAttenteMax   = 180;              // Attente maximale de MT5 par journee (secondes)

#define VERSION_FORMAT   1
#define JOUR_S           86400
#define LIGNES_PAR_BLOC  256
#define DOSSIER          "ScalpIA_ticks"
#define ATTENTE_VIDE_MS  15000     // duree pendant laquelle un jour de semaine vide est redemande
#define VIDES_DE_SUITE   5         // apres tant de jours de semaine vides de suite, on n'insiste plus
#define ESSAIS_TROUS     3         // nombre d'executions (terminal connecte) qui redemandent un mois troue

//+------------------------------------------------------------------+
//| Textes, temps                                                    |
//+------------------------------------------------------------------+
string Guillemets(const string s)
  {
   string r = "\"";
   int n = StringLen(s);
   for(int i = 0; i < n; i++)
     {
      ushort c = StringGetCharacter(s,i);
      if(c == 34)
         r += "\\\"";
      else
         if(c == 92)
            r += "\\\\";
         else
            if(c < 32 || c > 126)
               r += StringFormat("\\u%04x",(uint)c);
            else
               r += StringSubstr(s,i,1);
     }
   return(r + "\"");
  }

string Iso(const long secondes)
  {
   MqlDateTime d;
   if(secondes <= 0 || !TimeToStruct((datetime)secondes,d))
      return("null");
   return(StringFormat("\"%04d-%02d-%02dT%02d:%02d:%02d\"",d.year,d.mon,d.day,d.hour,d.min,d.sec));
  }

//--- secondes (depuis 1970) de minuit, le n-ieme dimanche du mois ; n = 0 : le dernier
long Dimanche(const int annee,const int mois,const int n)
  {
   MqlDateTime d;
   ZeroMemory(d);
   d.year = (n == 0 && mois == 12) ? annee + 1 : annee;
   d.mon  = (n == 0) ? mois % 12 + 1 : mois;
   d.day  = 1;
   long premier = (long)StructToTime(d) / JOUR_S;
   int jsem = (int)((premier + 4) % 7);            // 0 = dimanche (1970-01-01 etait un jeudi)
   long premierDimanche = premier + (7 - jsem) % 7;
   return((n == 0 ? premierDimanche - 7 : premierDimanche + 7 * (n - 1)) * JOUR_S);
  }

ENUM_REGLE_HEURE g_regle = REGLE_NEW_YORK_7;   // regle retenue (jamais REGLE_AUTO apres ChoisirRegle)
int  g_decalageFixe = 7200;
int  g_annee = 0;                              // annee des dates de changement d'heure gardees
long g_anneeDebut = 0, g_anneeFin = 0;         // bornes UTC de cette annee
long g_eteDebut = 0, g_eteFin = 0;             // heure d'ete : [debut, fin[ en secondes UTC

//--- decalage serveur - UTC, en secondes, a un instant UTC
int DecalageAUtc(const long utc,const ENUM_REGLE_HEURE regle)
  {
   if(regle == REGLE_FIXE)
      return(g_decalageFixe);
   static ENUM_REGLE_HEURE regleGardee = REGLE_AUTO;
   if(utc < g_anneeDebut || utc >= g_anneeFin || regle != regleGardee)
     {
      MqlDateTime d;
      if(!TimeToStruct((datetime)utc,d))
         return(7200);
      g_annee = d.year;
      MqlDateTime a;
      ZeroMemory(a);
      a.year = g_annee;
      a.mon = 1;
      a.day = 1;
      g_anneeDebut = (long)StructToTime(a);
      a.year = g_annee + 1;
      g_anneeFin = (long)StructToTime(a);
      if(regle == REGLE_EUROPE_EST)
        {
         g_eteDebut = Dimanche(g_annee,3,0) + 3600;       // 01:00 UTC
         g_eteFin   = Dimanche(g_annee,10,0) + 3600;
        }
      else
        {
         g_eteDebut = Dimanche(g_annee,3,2) + 7 * 3600;   // 02:00 a New York (heure d'hiver)
         g_eteFin   = Dimanche(g_annee,11,1) + 6 * 3600;  // 02:00 a New York (heure d'ete)
        }
      regleGardee = regle;
     }
   return((utc >= g_eteDebut && utc < g_eteFin) ? 10800 : 7200);
  }

//--- decalage serveur - UTC a un instant donne en heure du serveur
//    (heure doublee du passage a l'heure d'hiver : la premiere des deux est choisie)
int DecalageAuServeur(const long serveur)
  {
   if(g_regle == REGLE_FIXE)
      return(g_decalageFixe);
   return(DecalageAUtc(serveur - 10800,g_regle) == 10800 ? 10800 : 7200);
  }

//--- instant UTC (secondes) -> heure du serveur
long VersServeur(const long utc) { return(utc + DecalageAUtc(utc,g_regle)); }

string TexteLogique(const bool v) { return(v ? "true" : "false"); }

string Message(const string texte) { return("ScalpIA export | " + texte); }

long DebutMois(const int annee,const int mois)
  {
   MqlDateTime d;
   ZeroMemory(d);
   d.year = annee;
   d.mon = mois;
   d.day = 1;
   return((long)StructToTime(d));
  }

//+------------------------------------------------------------------+
//| Regle d'heure                                                    |
//+------------------------------------------------------------------+
string g_motifRegle = "";
bool   g_plausible = false;     // le decalage a pu etre mesure
int    g_mesure = 0;            // decalage mesure maintenant, au quart d'heure (secondes)
long   g_brut = 0;              // decalage mesure sans arrondi

void ChoisirRegle(const bool connecte)
  {
   g_decalageFixe = InpDecalageFixe;
   long serveur = (long)TimeTradeServer();
   long gmt = (long)TimeGMT();
   g_brut = serveur - gmt;
   g_mesure = (int)(MathRound((double)g_brut / 900.0) * 900.0);
   g_plausible = connecte && serveur > 0 && gmt > 0 && MathAbs((double)g_mesure) <= 14.0 * 3600.0;
   if(InpRegle != REGLE_AUTO)
     {
      g_regle = InpRegle;
      g_motifRegle = "imposee par le parametre";
     }
   else
      if(!g_plausible)
        {
         g_regle = REGLE_NEW_YORK_7;
         g_motifRegle = "par defaut : le decalage n'a pas pu etre mesure";
        }
      else
         if(g_mesure == DecalageAUtc(gmt,REGLE_NEW_YORK_7))
           {
            g_regle = REGLE_NEW_YORK_7;
            g_motifRegle = "le decalage mesure est celui de New York + 7 h";
           }
         else
            if(g_mesure == DecalageAUtc(gmt,REGLE_EUROPE_EST))
              {
               g_regle = REGLE_EUROPE_EST;
               g_motifRegle = "le decalage mesure est celui de l'Europe de l'Est, pas celui de New York + 7 h";
              }
            else
              {
               g_regle = REGLE_FIXE;
               g_decalageFixe = g_mesure;
               g_motifRegle = "aucune regle connue ne donne le decalage mesure : decalage fixe, faux de l'autre cote d'un changement d'heure";
              }
   Print(Message("regle d'heure " + EnumToString(g_regle) + " (" + g_motifRegle + ")"));
   if(g_plausible && DecalageAUtc(gmt,g_regle) != g_mesure)
      Print(Message(StringFormat("ATTENTION : decalage mesure %d s, decalage applique %d s",g_mesure,DecalageAUtc(gmt,g_regle))));
  }

//--- signature de la regle, ecrite dans chaque fichier _etat : si elle change, le mois est refait
string SignatureRegle()
  {
   string s = EnumToString(g_regle);
   if(g_regle == REGLE_FIXE)
      s += "_" + IntegerToString(g_decalageFixe);
   return(s);
  }

//+------------------------------------------------------------------+
//| Fichiers                                                         |
//+------------------------------------------------------------------+
//--- nom de symbole utilisable dans un nom de fichier Windows
string NomSur(const string sym)
  {
   string r = "";
   for(int i = 0; i < StringLen(sym); i++)
     {
      ushort c = StringGetCharacter(sym,i);
      bool ok = (c >= 48 && c <= 57) || (c >= 65 && c <= 90) || (c >= 97 && c <= 122) || c == 46 || c == 45 || c == 95;
      r += ok ? StringSubstr(sym,i,1) : "_";
     }
   return(r);
  }

bool EcrireTexteFichier(const string nom,const string contenu)
  {
   ResetLastError();
   int h = FileOpen(nom + ".tmp",FILE_WRITE | FILE_TXT | FILE_ANSI,'\t',CP_UTF8);
   if(h == INVALID_HANDLE)
     {
      Print(Message("ERREUR : impossible de creer MQL5\\Files\\" + nom + ".tmp (erreur " + IntegerToString(GetLastError()) + ")"));
      return(false);
     }
   bool ok = FileWriteString(h,contenu) >= (uint)StringLen(contenu);
   FileClose(h);
   if(!ok || !FileMove(nom + ".tmp",0,nom,FILE_REWRITE))
     {
      Print(Message("ERREUR : ecriture de MQL5\\Files\\" + nom + " impossible (erreur " + IntegerToString(GetLastError()) + ")"));
      return(false);
     }
   return(true);
  }

//--- ce qu'on sait d'un mois
struct Mois
  {
   int               annee;
   int               mois;
   string            etat;            // "complet", "complet_avec_trous", "en_cours", "incomplet", "vide", "borne", "ancien_garde"
   string            regle;           // regle d'heure du fichier CSV present (SignatureRegle, ou "inconnue")
   int               essais;          // executions, terminal connecte, qui ont trouve ce mois avec des trous
   bool              repris;          // garde d'une execution precedente
   long              ticks;
   long              sansPrix;        // ticks dont le bid ou l'ask est <= 0 (ecrits quand meme)
   long              reculs;          // ticks dont le temps serveur est plus petit que le precedent
   long              premierUtc;      // ms
   long              dernierUtc;      // ms
   long              premierServeur;  // ms
   long              dernierServeur;  // ms
   long              octets;
   string            joursVides;      // jours de semaine sans aucun tick (heure du serveur)
   string            joursErreur;     // jours que MT5 n'a pas su lire entierement
  };

void ViderMois(Mois &m,const int annee,const int mois)
  {
   m.annee = annee;
   m.mois = mois;
   m.etat = "";
   m.regle = "";
   m.essais = 0;
   m.repris = false;
   m.ticks = 0;
   m.sansPrix = 0;
   m.reculs = 0;
   m.premierUtc = 0;
   m.dernierUtc = 0;
   m.premierServeur = 0;
   m.dernierServeur = 0;
   m.octets = 0;
   m.joursVides = "";
   m.joursErreur = "";
  }

bool g_connecte = false;       // terminal connecte au lancement
long g_premierJour = 0;        // jour (serveur) du plus ancien tick, si MT5 l'a donne sans erreur ; 0 = inconnu
int  g_videsDeSuite = 0;       // jours de semaine vides de suite

string EtatEnTexte(const Mois &m)
  {
   string s = "version=" + IntegerToString(VERSION_FORMAT) + "\r\n";
   s += "etat=" + m.etat + "\r\n";
   s += "regle=" + m.regle + "\r\n";
   s += "essais=" + IntegerToString(m.essais) + "\r\n";
   s += "ticks=" + IntegerToString(m.ticks) + "\r\n";
   s += "sans_prix=" + IntegerToString(m.sansPrix) + "\r\n";
   s += "reculs=" + IntegerToString(m.reculs) + "\r\n";
   s += "premier_utc=" + IntegerToString(m.premierUtc) + "\r\n";
   s += "dernier_utc=" + IntegerToString(m.dernierUtc) + "\r\n";
   s += "premier_serveur=" + IntegerToString(m.premierServeur) + "\r\n";
   s += "dernier_serveur=" + IntegerToString(m.dernierServeur) + "\r\n";
   s += "octets=" + IntegerToString(m.octets) + "\r\n";
   s += "jours_vides=" + m.joursVides + "\r\n";
   s += "jours_en_erreur=" + m.joursErreur + "\r\n";
   s += "fin=1\r\n";
   return(s);
  }

//--- relit un fichier _etat ; vrai seulement s'il est entier et si le CSV a la taille notee
bool LireEtat(const string base,Mois &m)
  {
   int annee = m.annee, mois = m.mois;
   string nom = base + "_etat.txt";
   if(!FileIsExist(nom) || !FileIsExist(base + ".csv"))
      return(false);
   int h = FileOpen(nom,FILE_READ | FILE_TXT | FILE_ANSI,'\t',CP_UTF8);
   if(h == INVALID_HANDLE)
      return(false);
   string version = "", fin = "";
   while(!FileIsEnding(h))
     {
      string ligne = FileReadString(h);
      int e = StringFind(ligne,"=");
      if(e <= 0)
         continue;
      string cle = StringSubstr(ligne,0,e);
      string val = StringLen(ligne) > e + 1 ? StringSubstr(ligne,e + 1) : "";
      if(cle == "version")         version = val;
      if(cle == "etat")            m.etat = val;
      if(cle == "regle")           m.regle = val;
      if(cle == "essais")          m.essais = (int)StringToInteger(val);
      if(cle == "ticks")           m.ticks = StringToInteger(val);
      if(cle == "sans_prix")       m.sansPrix = StringToInteger(val);
      if(cle == "reculs")          m.reculs = StringToInteger(val);
      if(cle == "premier_utc")     m.premierUtc = StringToInteger(val);
      if(cle == "dernier_utc")     m.dernierUtc = StringToInteger(val);
      if(cle == "premier_serveur") m.premierServeur = StringToInteger(val);
      if(cle == "dernier_serveur") m.dernierServeur = StringToInteger(val);
      if(cle == "octets")          m.octets = StringToInteger(val);
      if(cle == "jours_vides")     m.joursVides = val;
      if(cle == "jours_en_erreur") m.joursErreur = val;
      if(cle == "fin")             fin = val;
     }
   FileClose(h);
   if(version == IntegerToString(VERSION_FORMAT) && fin == "1" && FileGetInteger(base + ".csv",FILE_SIZE) == m.octets)
      return(true);
   ViderMois(m,annee,mois);
   return(false);
  }

//--- le mois est-il fini, avec la meme regle d'heure ? (un mois troue l'est apres ESSAIS_TROUS essais)
bool MoisDejaFait(const string base,Mois &m)
  {
   if(!LireEtat(base,m) || m.regle != SignatureRegle())
      return(false);
   return(m.etat == "complet" || (m.etat == "complet_avec_trous" && m.essais >= ESSAIS_TROUS));
  }

//--- ce que contient un CSV deja present
struct AncienCsv
  {
   bool              existe;
   long              dedans;          // ticks compris dans le mois tel que la regle d'aujourd'hui le delimite
   long              mini;            // plus petit et plus grand temps serveur (ms)
   long              maxi;
  };

//--- compte les ticks du CSV deja present, pour ne jamais le remplacer par un fichier qui en a perdu.
//    [deMs, aMs[ : le mois entier, en heure du serveur. Rend false si le fichier ne peut pas etre ouvert.
bool LireAncienCsv(const string nom,const long deMs,const long aMs,AncienCsv &a,Mois &m)
  {
   a.existe = false;
   a.dedans = 0;
   a.mini = 0;
   a.maxi = 0;
   if(!FileIsExist(nom))
      return(true);
   ResetLastError();
   int h = FileOpen(nom,FILE_READ | FILE_TXT | FILE_ANSI,'\t',CP_UTF8);
   if(h == INVALID_HANDLE)
     {
      Print(Message("ERREUR : impossible de relire MQL5\\Files\\" + nom + " (erreur " + IntegerToString(GetLastError()) + ")"));
      return(false);
     }
   a.existe = true;
   while(!FileIsEnding(h) && !IsStopped())
     {
      string c[];
      if(StringSplit(FileReadString(h),',',c) != 5)
         continue;
      long serveur = StringToInteger(c[1]);
      if(serveur <= 0)
         continue;                                    // en-tete ou ligne abimee
      long utc = StringToInteger(c[0]);
      if(m.ticks == 0)
        {
         m.premierUtc = utc;
         m.premierServeur = serveur;
         a.mini = serveur;
         a.maxi = serveur;
        }
      else
         if(serveur < m.dernierServeur)
            m.reculs++;
      if(StringToDouble(c[2]) <= 0.0 || StringToDouble(c[3]) <= 0.0)
         m.sansPrix++;
      m.dernierUtc = utc;
      m.dernierServeur = serveur;
      m.ticks++;
      a.mini = MathMin(a.mini,serveur);
      a.maxi = MathMax(a.maxi,serveur);
      if(serveur >= deMs && serveur < aMs)
         a.dedans++;
     }
   bool entier = FileIsEnding(h);                     // faux si le script a ete arrete pendant la lecture
   FileClose(h);
   m.octets = FileGetInteger(nom,FILE_SIZE);
   return(entier);
  }

//+------------------------------------------------------------------+
//| Lecture des ticks                                                |
//+------------------------------------------------------------------+
//--- lit [deMs, aMs] en attendant la synchronisation ; rend le nombre de ticks ou -1.
//    Une reponse vide sans erreur n'est crue qu'apres trois demandes ET attenteVideMs : elle peut aussi vouloir dire
//    que le telechargement n'a pas commence.
int LireTicks(const string sym,MqlTick &t[],const long deMs,const long aMs,const ulong attenteVideMs,bool &complet,int &erreur)
  {
   ulong attenteMs = (ulong)MathMax(1,InpAttenteMax) * 1000;
   ulong debut = GetTickCount64();
   int n = -1;
   int vides = 0, identiques = 0, nPrecedent = -1;
   complet = false;
   erreur = 0;
   while(!IsStopped())
     {
      ResetLastError();
      n = CopyTicksRange(sym,t,COPY_TICKS_ALL,(ulong)deMs,(ulong)aMs);
      erreur = GetLastError();
      if(n > 0 && erreur == 0)
        {
         complet = true;
         return(n);
        }
      if(n == 0 && erreur == 0)
        {
         vides++;
         if(vides >= 3 && GetTickCount64() - debut >= MathMin(attenteVideMs,attenteMs / 2))
           {
            complet = true;
            return(0);
           }
        }
      if(erreur == ERR_MARKET_UNKNOWN_SYMBOL || erreur == ERR_MARKET_NOT_SELECTED || erreur == ERR_NOT_ENOUGH_MEMORY)
         return(n);
      if(n > 0)
        {
         identiques = (n == nPrecedent) ? identiques + 1 : 0;
         nPrecedent = n;
         if(identiques >= 2)
            return(n);
        }
      if(GetTickCount64() - debut >= attenteMs)
         return(n);
      Sleep(vides > 0 && vides < 3 && erreur == 0 ? 100 : 500);
     }
   return(n);
  }

//--- temps serveur (secondes) du plus ancien tick disponible ; 0 si aucun
long ChercherPremierTick(const string sym)
  {
   long ancien = 0;
   ulong debut = GetTickCount64();
   g_premierJour = 0;
   Print(Message("recherche du plus ancien tick (MT5 telecharge l'historique, cela peut prendre quelques minutes)..."));
   //--- 1. MT5 synchronise tout l'historique a partir de la date demandee, puis rend le premier tick
   while(!IsStopped())
     {
      MqlTick t[];
      ResetLastError();
      int n = CopyTicks(sym,t,COPY_TICKS_ALL,1,1);
      int e = GetLastError();
      if(n > 0 && (ancien == 0 || t[0].time_msc / 1000 < ancien))
         ancien = t[0].time_msc / 1000;
      if(n > 0 && e == 0)
        {
         g_premierJour = ancien / JOUR_S;             // les jours d'avant ne sont pas des trous
         break;
        }
      if(GetTickCount64() - debut >= (ulong)MathMax(1,InpAttenteMax) * 1000)
         break;
      Sleep(1000);
     }
   if(ancien == 0)
      return(0);
   //--- 2. controle : y a-t-il des ticks avant ? (la synchronisation peut ne pas etre finie)
   MqlDateTime d;
   if(!TimeToStruct((datetime)ancien,d))
      return(ancien);
   int annee = d.year, mois = d.mon, vides = 0;
   while(vides < 2 && !IsStopped())
     {
      mois--;
      if(mois == 0)
        {
         mois = 12;
         annee--;
        }
      long premier = DebutMois(annee,mois);
      long jour = premier + ((10 - (premier / JOUR_S + 4) % 7) % 7 + 7) * JOUR_S;     // deuxieme mercredi
      MqlTick t[];
      bool complet = false;
      int erreur = 0;
      int n = LireTicks(sym,t,jour * 1000,(jour + JOUR_S) * 1000 - 1,0,complet,erreur);
      if(n > 0)
        {
         ancien = premier;                            // au plus tot : le debut de ce mois
         g_premierJour = 0;                           // le premier jour exact n'est plus connu
         vides = 0;
        }
      else
         vides++;
     }
   return(ancien);
  }

//+------------------------------------------------------------------+
//| Un mois                                                          |
//+------------------------------------------------------------------+
void AjouterJour(string &liste,const long secondes)
  {
   if(StringLen(liste) > 0)
      liste += " ";
   liste += TimeToString((datetime)secondes,TIME_DATE);
  }

//--- exporte le mois UTC ; [deUtc, aUtc[ en secondes : la partie demandee. Rend false si un fichier n'a pas pu etre ecrit.
bool ExporterMois(const string sym,const string base,const int decimales,Mois &m,const long deUtc,const long aUtc,
                  const long maintenantUtc)
  {
   string provisoire = base + ".csv.tmp";
   long finMois = DebutMois(m.mois == 12 ? m.annee + 1 : m.annee,m.mois % 12 + 1);
   AncienCsv ancien;
   Mois garde;
   ViderMois(garde,m.annee,m.mois);
   if(!LireAncienCsv(base + ".csv",VersServeur(DebutMois(m.annee,m.mois)) * 1000,VersServeur(finMois) * 1000,ancien,garde))
      return(false);
   Mois note;
   ViderMois(note,m.annee,m.mois);
   bool etatLu = LireEtat(base,note);
   if(etatLu && !InpToutRefaire && note.etat == "complet_avec_trous" && note.regle == SignatureRegle())
      m.essais = note.essais;
   m.regle = SignatureRegle();
   long communs = 0;                                  // ticks recus maintenant, sur la periode de l'ancien fichier
   ResetLastError();
   int h = FileOpen(provisoire,FILE_WRITE | FILE_TXT | FILE_ANSI,'\t',CP_UTF8);
   if(h == INVALID_HANDLE)
     {
      Print(Message("ERREUR : impossible de creer MQL5\\Files\\" + provisoire + " (erreur " + IntegerToString(GetLastError()) + ")"));
      return(false);
     }
   bool ecrit = FileWriteString(h,"temps_ms_utc,temps_ms_serveur,bid,ask,drapeaux\r\n") > 0;
   long debutS = VersServeur(deUtc) * 1000;            // bornes en heure du serveur, ms
   long finS   = VersServeur(aUtc) * 1000;             // exclue
   long de = debutS;
   while(de < finS && ecrit && !IsStopped())
     {
      long jour = de / 1000 / JOUR_S;
      long a = MathMin((jour + 1) * JOUR_S * 1000,finS);      // jusqu'a la fin de la journee du serveur
      MqlTick t[];
      bool complet = false;
      int erreur = 0;
      int jsem = (int)((jour + 4) % 7);
      //--- jour de semaine dont ce mois contient la plus grande partie (les bords du mois UTC coupent une journee), fini,
      //    et pas anterieur au premier tick du courtier : il devrait contenir des ticks
      bool attendu = jsem >= 1 && jsem <= 5 && a == (jour + 1) * JOUR_S * 1000 && a - de >= (long)12 * 3600 * 1000 && jour >= g_premierJour;
      bool insister = attendu && g_connecte && g_videsDeSuite < VIDES_DE_SUITE;
      int n = LireTicks(sym,t,de,a - 1,insister ? ATTENTE_VIDE_MS : 0,complet,erreur);
      if(!complet)
        {
         AjouterJour(m.joursErreur,jour * JOUR_S);
         Print(Message(StringFormat("%s : lecture incomplete, %d ticks recus, erreur %d",TimeToString((datetime)(jour * JOUR_S),TIME_DATE),n,erreur)));
        }
      if(n > 0)
         g_videsDeSuite = 0;
      if(n <= 0 && complet && attendu)
        {
         AjouterJour(m.joursVides,jour * JOUR_S);
         g_videsDeSuite++;
        }
      string bloc = "";
      int lignes = 0;
      long minutePrec = -1;
      long decalageMs = 0;
      for(int i = 0; i < n && ecrit; i++)
        {
         long serveur = t[i].time_msc;
         if(serveur < de || serveur >= a)
            continue;                                 // hors de la tranche demandee
         long minute = serveur / 60000;
         if(minute != minutePrec)
           {
            decalageMs = (long)DecalageAuServeur(serveur / 1000) * 1000;
            minutePrec = minute;
           }
         long utc = serveur - decalageMs;
         if(t[i].bid <= 0.0 || t[i].ask <= 0.0)
            m.sansPrix++;
         if(m.ticks > 0 && serveur < m.dernierServeur)
            m.reculs++;
         if(m.ticks == 0)
           {
            m.premierUtc = utc;
            m.premierServeur = serveur;
           }
         m.dernierUtc = utc;
         m.dernierServeur = serveur;
         m.ticks++;
         if(ancien.existe && serveur >= ancien.mini && serveur <= ancien.maxi)
            communs++;
         bloc += IntegerToString(utc) + "," + IntegerToString(serveur) + "," + DoubleToString(t[i].bid,decimales) + "," +
                 DoubleToString(t[i].ask,decimales) + "," + IntegerToString((long)t[i].flags) + "\r\n";
         lignes++;
         if(lignes >= LIGNES_PAR_BLOC)
           {
            ecrit = FileWriteString(h,bloc) >= (uint)StringLen(bloc);
            bloc = "";
            lignes = 0;
           }
        }
      if(lignes > 0 && ecrit)
         ecrit = FileWriteString(h,bloc) >= (uint)StringLen(bloc);
      Comment(StringFormat("ScalpIA : export de %s, %04d-%02d, jour %s, %I64d ticks...",sym,m.annee,m.mois,
                           TimeToString((datetime)(jour * JOUR_S),TIME_DATE),m.ticks));
      de = a;
     }
   int erreurEcriture = GetLastError();
   FileFlush(h);
   m.octets = (long)FileSize(h);
   FileClose(h);
   if(!ecrit)
     {
      Print(Message("ERREUR : ecriture impossible dans MQL5\\Files\\" + provisoire + " (erreur " + IntegerToString(erreurEcriture) + ", disque plein ?)"));
      return(false);
     }
   if(de < finS)                                       // script arrete avant la fin du mois
      AjouterJour(m.joursErreur,de / 1000 / JOUR_S * JOUR_S);
   //--- ne jamais remplacer un fichier par un autre qui a perdu des ticks (script arrete, ou historique efface par le
   //    courtier). On compte les ticks de la meme periode : la taille ne dit rien quand la regle d'heure a change.
   if(ancien.existe && (m.ticks == 0 || communs < ancien.dedans))
     {
      FileDelete(provisoire);
      garde.etat = "ancien_garde";
      garde.regle = etatLu ? note.regle : "inconnue";
      garde.joursVides = etatLu ? note.joursVides : "";
      garde.joursErreur = etatLu ? note.joursErreur : "";
      garde.essais = etatLu ? note.essais : 0;
      if(etatLu && note.etat == "complet_avec_trous" && g_connecte)
        {
         note.essais++;
         garde.essais = note.essais;
         if(!EcrireTexteFichier(base + "_etat.txt",EtatEnTexte(note)))
            return(false);
        }
      m = garde;
      Print(Message(StringFormat("%04d-%02d : MT5 donne moins de ticks que le fichier deja present (%I64d contre %I64d), qui est garde avec sa regle d'heure %s (pour le refaire, l'effacer a la main)",
                                 m.annee,m.mois,communs,ancien.dedans,m.regle)));
      return(true);
     }
   //--- l'ancien fichier _etat n'est plus valable (regle changee, taille fausse ou export refait)
   if(FileIsExist(base + "_etat.txt") && !FileDelete(base + "_etat.txt"))
     {
      Print(Message("ERREUR : impossible d'effacer " + base + "_etat.txt (erreur " + IntegerToString(GetLastError()) + ")"));
      return(false);
     }
   if(m.ticks == 0)
     {
      m.etat = (StringLen(m.joursErreur) > 0) ? "incomplet" : "vide";
      m.octets = 0;
      FileDelete(provisoire);
      return(true);
     }
   if(!FileMove(provisoire,0,base + ".csv",FILE_REWRITE))
     {
      Print(Message("ERREUR : renommage de " + provisoire + " impossible (erreur " + IntegerToString(GetLastError()) + ")"));
      return(false);
     }
   if(StringLen(m.joursErreur) > 0)
      m.etat = "incomplet";
   else
      if(maintenantUtc < finMois + 3600)
         m.etat = "en_cours";
      else
         if(deUtc > DebutMois(m.annee,m.mois) || aUtc < finMois)
            m.etat = "borne";                         // coupe par les dates demandees
         else
            if(StringLen(m.joursVides) > 0)
              {
               m.etat = "complet_avec_trous";
               if(g_connecte)
                  m.essais++;                         // hors connexion, rien n'a pu etre redemande au courtier
              }
            else
               m.etat = "complet";
   return(EcrireTexteFichier(base + "_etat.txt",EtatEnTexte(m)));
  }

int CompterMots(const string mots)
  {
   string v[];
   return(StringLen(mots) == 0 ? 0 : MathMax(0,StringSplit(mots,' ',v)));
  }

//+------------------------------------------------------------------+
//| Compte rendu                                                     |
//+------------------------------------------------------------------+
string ListeJson(const string mots)
  {
   if(StringLen(mots) == 0)
      return("[]");
   string v[];
   int n = StringSplit(mots,' ',v);
   string s = "[";
   for(int i = 0; i < n; i++)
      s += (i > 0 ? ", " : "") + Guillemets(v[i]);
   return(s + "]");
  }

string InfoJson(const string sym,const int decimales,const Mois &mois[],const bool complet,const bool connecte,const double secondes)
  {
   long total = 0, premier = 0, dernier = 0, premierS = 0, dernierS = 0;
   string liste = "";
   for(int i = 0; i < ArraySize(mois); i++)
     {
      if(mois[i].ticks > 0)
        {
         total += mois[i].ticks;
         if(premier == 0)
           {
            premier = mois[i].premierUtc;
            premierS = mois[i].premierServeur;
           }
         dernier = mois[i].dernierUtc;
         dernierS = mois[i].dernierServeur;
        }
      if(i > 0)
         liste += ",";
      liste += StringFormat("\n  {\"mois\": \"%04d-%02d\", ",mois[i].annee,mois[i].mois);
      liste += "\"etat\": " + Guillemets(mois[i].etat) + ", \"regle\": " + Guillemets(mois[i].regle);
      liste += ", \"essais\": " + IntegerToString(mois[i].essais) + ", \"repris\": " + TexteLogique(mois[i].repris);
      liste += ", \"ticks\": " + IntegerToString(mois[i].ticks) + ", \"octets\": " + IntegerToString(mois[i].octets);
      liste += ", \"sans_prix\": " + IntegerToString(mois[i].sansPrix) + ", \"reculs\": " + IntegerToString(mois[i].reculs);
      liste += ", \"premier_ms_utc\": " + (mois[i].ticks > 0 ? IntegerToString(mois[i].premierUtc) : "null");
      liste += ", \"dernier_ms_utc\": " + (mois[i].ticks > 0 ? IntegerToString(mois[i].dernierUtc) : "null");
      liste += ", \"jours_vides\": " + ListeJson(mois[i].joursVides);
      liste += ", \"jours_en_erreur\": " + ListeJson(mois[i].joursErreur) + "}";
     }
   long gmt = (long)TimeGMT();
   string s = "{\n \"format\": \"ScalpIA_ticks\",\n \"version\": " + IntegerToString(VERSION_FORMAT) + ",\n";
   s += " \"symbole\": " + Guillemets(sym) + ",\n";
   s += " \"nom_de_fichier\": " + Guillemets(NomSur(sym)) + ",\n";
   s += " \"decimales\": " + IntegerToString(decimales) + ",\n";
   s += " \"terminal_connecte\": " + TexteLogique(connecte) + ",\n";
   s += " \"serveur\": " + Guillemets(AccountInfoString(ACCOUNT_SERVER)) + ",\n";
   s += " \"cree_utc\": " + Iso(gmt) + ",\n";
   s += " \"colonnes\": [\"temps_ms_utc\", \"temps_ms_serveur\", \"bid\", \"ask\", \"drapeaux\"],\n";
   s += " \"heure\": {\n";
   s += "  \"regle\": " + Guillemets(EnumToString(g_regle)) + ",\n";
   s += "  \"decalage_fixe_s\": " + (g_regle == REGLE_FIXE ? IntegerToString(g_decalageFixe) : "null") + ",\n";
   s += "  \"motif\": " + Guillemets(g_motifRegle) + ",\n";
   s += "  \"decalage_mesure_s\": " + (g_plausible ? IntegerToString(g_mesure) : "null") + ",\n";
   s += "  \"decalage_brut_s\": " + (g_plausible ? IntegerToString(g_brut) : "null") + ",\n";
   s += "  \"decalage_applique_maintenant_s\": " + IntegerToString(DecalageAUtc(gmt,g_regle)) + ",\n";
   s += "  \"exact\": \"temps_ms_serveur, tel que MT5 le donne\",\n";
   s += "  \"approche\": \"temps_ms_utc : calcule avec la regle ; la mesure ne prouve la regle que pour aujourd'hui, et l'heure doublee du passage a l'heure d'hiver est ambigue\"\n },\n";
   s += " \"ticks\": " + IntegerToString(total) + ",\n";
   s += " \"premier_ms_utc\": " + (total > 0 ? IntegerToString(premier) : "null") + ",\n";
   s += " \"dernier_ms_utc\": " + (total > 0 ? IntegerToString(dernier) : "null") + ",\n";
   s += " \"premier_ms_serveur\": " + (total > 0 ? IntegerToString(premierS) : "null") + ",\n";
   s += " \"dernier_ms_serveur\": " + (total > 0 ? IntegerToString(dernierS) : "null") + ",\n";
   s += " \"duree_s\": " + DoubleToString(secondes,1) + ",\n";
   s += " \"complet\": " + TexteLogique(complet) + ",\n";
   s += " \"mois\": [" + liste + "\n ]\n}\n";
   return(s);
  }

//+------------------------------------------------------------------+
void Exporter(const string sym,const bool connecte)
  {
   ulong t0 = GetTickCount64();
   g_connecte = connecte;
   long decimalesLues = 0;
   if(!SymbolInfoInteger(sym,SYMBOL_DIGITS,decimalesLues) || decimalesLues < 0 || decimalesLues > 8)
     {
      Print(Message("ERREUR : nombre de decimales de " + sym + " illisible (erreur " + IntegerToString(GetLastError()) + ")"));
      return;
     }
   int decimales = (int)decimalesLues;
   ChoisirRegle(connecte);

   //--- bornes de l'export, en UTC
   long maintenant = (long)TimeGMT();
   MqlTick dernier;
   if(SymbolInfoTick(sym,dernier) && dernier.time_msc > 0)
     {
      long vu = dernier.time_msc / 1000 - DecalageAuServeur(dernier.time_msc / 1000);
      maintenant = MathMax(maintenant,vu + 1);
     }
   long fin = (InpFin > 0) ? MathMin((long)InpFin,maintenant) : maintenant;
   long debut = (long)InpDebut;
   if(debut <= 0)
     {
      long ancien = ChercherPremierTick(sym);
      if(ancien <= 0)
        {
         Print(Message("aucun tick disponible pour " + sym + " (erreur " + IntegerToString(GetLastError()) + ")"));
         Alert("ScalpIA : aucun tick disponible pour " + sym + ". Le terminal est-il connecte ?");
         return;
        }
      ancien -= DecalageAuServeur(ancien);
      MqlDateTime d;
      TimeToStruct((datetime)ancien,d);
      debut = DebutMois(d.year,d.mon);                // le mois entier : rien n'existe avant
      Print(Message("premier mois : " + StringFormat("%04d-%02d",d.year,d.mon)));
     }
   if(debut >= fin)
     {
      Print(Message("ERREUR : la date de debut n'est pas avant la date de fin"));
      Alert("ScalpIA : la date de debut n'est pas avant la date de fin.");
      return;
     }

   string dossier = DOSSIER + "\\" + NomSur(sym);
   ResetLastError();
   if(!FolderCreate(dossier))
      Print(Message("creation du dossier MQL5\\Files\\" + dossier + " : erreur " + IntegerToString(GetLastError())));
   string prefixe = dossier + "\\" + NomSur(sym);

   Mois mois[];
   bool ok = true;
   MqlDateTime d;
   TimeToStruct((datetime)debut,d);
   int annee = d.year, numero = d.mon;
   while(ok && !IsStopped() && DebutMois(annee,numero) < fin)
     {
      if(TerminalInfoInteger(TERMINAL_DISK_SPACE) < 500)
        {
         Print(Message("ERREUR : moins de 500 Mo libres sur le disque, export arrete"));
         ok = false;
         break;
        }
      Mois m;
      ViderMois(m,annee,numero);
      string base = prefixe + StringFormat("_%04d_%02d",annee,numero);
      int anneeSuiv = (numero == 12) ? annee + 1 : annee;
      int moisSuiv = numero % 12 + 1;
      if(!InpToutRefaire && MoisDejaFait(base,m))
        {
         m.repris = true;
         Print(Message(StringFormat("%04d-%02d : deja %s (%I64d ticks), garde",annee,numero,m.etat,m.ticks)));
        }
      else
        {
         ViderMois(m,annee,numero);
         ok = ExporterMois(sym,base,decimales,m,MathMax(debut,DebutMois(annee,numero)),MathMin(fin,DebutMois(anneeSuiv,moisSuiv)),maintenant);
         Print(Message(StringFormat("%04d-%02d : %s, %I64d ticks",annee,numero,ok ? m.etat : "ECHEC",m.ticks)));
         if(StringLen(m.joursVides) > 0)
            Print(Message(StringFormat("%04d-%02d : jours de semaine sans aucun tick (jour ferie, ou ticks manquants) : %s",annee,numero,m.joursVides)));
         if(!ok)
           {
            //--- decrire le fichier reste en place, s'il est connu, et non celui qui n'a pas pu etre ecrit
            ViderMois(m,annee,numero);
            m.etat = LireEtat(base,m) ? "ancien_garde" : "incomplet";
           }
        }
      int n = ArraySize(mois);
      if(ArrayResize(mois,n + 1,24) != n + 1)
        {
         Print(Message("ERREUR : memoire insuffisante"));
         ok = false;
         break;
        }
      mois[n] = m;
      annee = anneeSuiv;
      numero = moisSuiv;
     }
   bool complet = ok && !IsStopped();
   long total = 0;
   int incomplets = 0, joursVides = 0, troues = 0;
   for(int i = 0; i < ArraySize(mois); i++)
     {
      total += mois[i].ticks;
      if(mois[i].etat == "incomplet")
         incomplets++;
      joursVides += CompterMots(mois[i].joursVides);
      if(mois[i].etat == "complet_avec_trous" && mois[i].essais < ESSAIS_TROUS)
         troues++;
     }
   double secondes = (double)(GetTickCount64() - t0) / 1000.0;
   bool info = EcrireTexteFichier(prefixe + "_info.json",InfoJson(sym,decimales,mois,complet,connecte,secondes));
   Print(Message(StringFormat("%s en %.0f s : %s, %I64d ticks, %d mois dont %d incomplets, %d jours de semaine sans aucun tick. Dossier : MQL5\\Files\\%s (menu Fichier > Ouvrir le dossier des donnees)",
                              complet && info ? "FINI" : "ARRETE",secondes,sym,total,ArraySize(mois),incomplets,joursVides,dossier)));
   if(incomplets > 0)
      Print(Message("des mois sont incomplets : relancez le script plus tard, seuls ces mois et le mois en cours seront refaits"));
   if(joursVides > 0)
      Print(Message("jours de semaine sans aucun tick : normal pour un jour ferie, sinon des ticks manquent. " +
                    (troues > 0 ? "Relancez le script : " + IntegerToString(troues) + " mois seront redemandes (" + IntegerToString(ESSAIS_TROUS) + " essais au plus). " : "") +
                    "Pour tout redemander : reglage 'Refaire aussi les mois deja termines' sur true"));
   if(!IsStopped())
      Alert((complet && info ? "ScalpIA : export fini, " : "ScalpIA : export arrete sur une erreur (onglet Experts), ") + IntegerToString(total) + " ticks de " + sym +
            ", " + IntegerToString(incomplets) + " mois incomplet(s), " + IntegerToString(joursVides) + " jour(s) de semaine sans aucun tick" +
            (incomplets + troues > 0 ? " : relancez le script pour redemander ce qui manque" : "") + ". Dossier : MQL5\\Files\\" + dossier);
  }

//+------------------------------------------------------------------+
void OnStart()
  {
   string sym = InpSymbole;
   StringTrimLeft(sym);
   StringTrimRight(sym);
   if(StringLen(sym) == 0)
      sym = _Symbol;
   bool connecte = TerminalInfoInteger(TERMINAL_CONNECTED) != 0;
   if(!connecte)
      Print(Message("ATTENTION : le terminal n'est pas connecte ; seuls les ticks deja telecharges seront exportes"));
   bool personnalise = false;
   ResetLastError();
   if(!SymbolExist(sym,personnalise))
     {
      Print(Message("ERREUR : le symbole " + sym + " n'existe pas chez ce courtier (erreur " + IntegerToString(GetLastError()) + ")"));
      Alert("ScalpIA : le symbole " + sym + " n'existe pas chez ce courtier.");
      return;
     }
   long dejaLa = 0;
   if(!SymbolInfoInteger(sym,SYMBOL_SELECT,dejaLa))
      dejaLa = 0;
   if(dejaLa == 0 && !SymbolSelect(sym,true))
     {
      Print(Message("ERREUR : impossible d'ajouter " + sym + " a l'Observation du marche (erreur " + IntegerToString(GetLastError()) + ")"));
      return;
     }
   Exporter(sym,connecte);
   Comment("");
   if(dejaLa == 0 && !SymbolSelect(sym,false))
      Print(Message(sym + " n'a pas pu etre retire de l'Observation du marche (sans gravite)"));
  }
//+------------------------------------------------------------------+
