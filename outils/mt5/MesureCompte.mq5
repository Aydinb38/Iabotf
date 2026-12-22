//+------------------------------------------------------------------+
//|                                                 MesureCompte.mq5 |
//|  ScalpIA - mesure des vraies conditions du compte                |
//|                                                                  |
//|  SCRIPT a glisser sur n'importe quel graphique du MT5 Fusion     |
//|  connecte au compte demo. Il LIT seulement : aucun ordre n'est   |
//|  passe. Il ecrit un seul fichier :                               |
//|      MQL5\Files\ScalpIA_mesure_compte.json                       |
//|                                                                  |
//|  Contenu : le compte SANS numero ni nom, le terminal, l'horloge, |
//|  et pour chaque indice : fiche du contrat, marges, swaps,        |
//|  seances, spread heure par heure, silences de cotation.          |
//|  Une valeur que MT5 ne donne pas est ecrite null.                |
//|                                                                  |
//|  Format exact : docs/recherche/outils_mt5_proprietaire.md        |
//|  Lecteur      : outils/mt5/lire_mesure_compte.py                 |
//|                                                                  |
//|  Regles suivies :                                                |
//|   - le numero de compte et le nom du titulaire ne sont jamais    |
//|     demandes a MT5 ; les chemins Windows (qui contiennent souvent|
//|     le nom de la personne) ne sont ni ecrits ni affiches ;       |
//|   - le fichier est prepare sous un nom provisoire puis renomme : |
//|     un arret en cours de route ne laisse pas un fichier tronque ;|
//|   - tout texte non ASCII est ecrit \uXXXX : le fichier est de    |
//|     l'UTF-8 valide quelle que soit la langue de Windows ;        |
//|   - les jours sont lus du plus recent au plus ancien : si le     |
//|     temps manque, ce sont les jours recents qui sont mesures.    |
//+------------------------------------------------------------------+
#property copyright "ScalpIA"
#property version   "1.01"
#property description "Mesure les conditions reelles du compte (contrats, marges, seances, spreads par heure)."
#property description "Ne passe AUCUN ordre. N'ecrit ni le numero de compte ni le nom du titulaire."
#property script_show_inputs

//--- regle de decalage entre l'heure du serveur et l'heure UTC
enum ENUM_REGLE_HEURE
  {
   REGLE_AUTO,            // Choisie d'apres l'horloge du terminal
   REGLE_NEW_YORK_7,      // New York + 7 h (UTC+2 / UTC+3, dates americaines)
   REGLE_EUROPE_EST,      // UTC+2 / UTC+3, dates europeennes
   REGLE_FIXE             // Decalage fixe (parametre suivant)
  };

input string InpIndices       = "NAS100,US500,US30,GER40,UK100,FRA40,EUSTX50,AUS200,JP225|JPN225,HK50,NETH25,CA60,E35,CHINAH"; // Indices (virgules ; | = autre nom possible)
input int    InpJours         = 14;                              // Jours de ticks a mesurer (calendaires)
input int    InpMinutesMax    = 8;                               // Duree maximale du script (minutes)
input int    InpMoisSonde     = 36;                              // Mois sondes en arriere pour le premier tick (0 = non)
input ENUM_REGLE_HEURE InpRegle = REGLE_AUTO;                    // Regle heure serveur -> UTC
input int    InpDecalageFixe  = 7200;                            // Decalage fixe en secondes (si regle fixe)
input string InpFichier       = "ScalpIA_mesure_compte.json";    // Fichier ecrit dans MQL5\Files

#define VERSION_FORMAT      1
#define JOUR_S              86400
#define NB_LIGNES           48        // 24 heures serveur puis 24 heures UTC
#define NB_CASES            20001     // histogramme : 1 case = 1 point ; la derniere = 20000 points et plus
#define SILENCE_MIN_MS      60000     // un silence plus court qu'une minute n'est pas note
#define SILENCES_GARDES     8         // les plus longs silences gardes par jour de semaine
#define TROU_FENETRE_MIN    10        // minutes sans aucun tick qui separent deux fenetres observees
#define DEPLACEMENT_POINTS  10000.0   // mouvement teste pour la valeur d'un point (evite l'arrondi au centime)

//+------------------------------------------------------------------+
//| Ecriture JSON                                                    |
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

string TexteNombre(const double v)
  {
   if(!MathIsValidNumber(v) || MathAbs(v) >= 1e300)
      return("null");
   return(StringFormat("%.15g",v));
  }

class CJson
  {
private:
   string            m_txt;
   bool              m_vide[16];
   int               m_niveau;
   void              Separer()
     {
      if(!m_vide[m_niveau])
         m_txt += ",";
      m_vide[m_niveau] = false;
      m_txt += "\n";
      for(int i = 0; i < m_niveau; i++)
         m_txt += " ";
     }
   void              Entrer(const string signe)
     {
      m_txt += signe;
      if(m_niveau < 15)
         m_niveau++;
      m_vide[m_niveau] = true;
     }
   void              Sortir(const string signe)
     {
      if(m_niveau > 0)
         m_niveau--;
      m_txt += signe;
     }
public:
                     CJson() { m_txt = "{"; m_niveau = 1; ArrayInitialize(m_vide,true); }
   void              Brut(const string cle,const string valeur) { Separer(); m_txt += Guillemets(cle) + ": " + valeur; }
   void              Texte(const string cle,const string v)     { Brut(cle,Guillemets(v)); }
   void              Nombre(const string cle,const double v)    { Brut(cle,TexteNombre(v)); }
   void              Entier(const string cle,const long v)      { Brut(cle,IntegerToString(v)); }
   void              Logique(const string cle,const bool v)     { Brut(cle,v ? "true" : "false"); }
   void              Nul(const string cle)                      { Brut(cle,"null"); }
   void              Objet(const string cle)                    { Separer(); m_txt += Guillemets(cle) + ": "; Entrer("{"); }
   void              FinObjet()                                 { Sortir("}"); }
   void              Liste(const string cle)                    { Separer(); m_txt += Guillemets(cle) + ": "; Entrer("["); }
   void              FinListe()                                 { Sortir("]"); }
   void              ElementBrut(const string valeur)           { Separer(); m_txt += valeur; }
   void              ObjetDeListe()                             { Separer(); Entrer("{"); }
   string            Fermer()                                   { m_txt += "\n}\n"; return(m_txt); }
  };

//+------------------------------------------------------------------+
//| Erreurs : au journal et dans le fichier                          |
//+------------------------------------------------------------------+
string g_erreurs[];       // messages de l'indice en cours (ou du debut du script)

void NoterErreur(const string ou,const string quoi,const int code)
  {
   string m = quoi + " : erreur " + IntegerToString(code);
   int n = ArraySize(g_erreurs);
   if(n < 60 && ArrayResize(g_erreurs,n + 1,16) == n + 1)
      g_erreurs[n] = m;
   PrintFormat("ScalpIA mesure | %s | %s",ou,m);
  }

//--- ajoute les messages en attente a "liste" (elements JSON separes par des virgules), puis les oublie
void ViderErreurs(string &liste)
  {
   for(int i = 0; i < ArraySize(g_erreurs); i++)
     {
      if(StringLen(liste) > 0)
         liste += ",";
      liste += "\n   " + Guillemets(g_erreurs[i]);
     }
   ArrayResize(g_erreurs,0);
  }

//+------------------------------------------------------------------+
//| Temps                                                            |
//+------------------------------------------------------------------+
ulong g_debutMs = 0;      // GetTickCount64 au lancement

ulong TempsEcoule()   { return(GetTickCount64() - g_debutMs); }
ulong TempsMax()      { return((ulong)MathMax(1,InpMinutesMax) * 60000); }
bool  TempsFini()     { return(IsStopped() || TempsEcoule() >= TempsMax()); }

string Iso(const long secondes)
  {
   MqlDateTime d;
   if(secondes <= 0 || !TimeToStruct((datetime)secondes,d))
      return("null");
   return(StringFormat("\"%04d-%02d-%02dT%02d:%02d:%02d\"",d.year,d.mon,d.day,d.hour,d.min,d.sec));
  }

string HeureMinute(const int minutes)
  {
   return(StringFormat("\"%02d:%02d\"",minutes / 60,minutes % 60));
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

void ChoisirRegle(CJson &j,const bool connecte)
  {
   g_decalageFixe = InpDecalageFixe;
   long serveur = (long)TimeTradeServer();
   long gmt     = (long)TimeGMT();
   long brut    = serveur - gmt;
   int  mesure  = (int)(MathRound((double)brut / 900.0) * 900.0);   // au quart d'heure
   bool plausible = connecte && serveur > 0 && gmt > 0 && MathAbs((double)mesure) <= 14.0 * 3600.0;
   int  ny = DecalageAUtc(gmt,REGLE_NEW_YORK_7);
   int  eu = DecalageAUtc(gmt,REGLE_EUROPE_EST);
   string motif;
   if(InpRegle != REGLE_AUTO)
     {
      g_regle = InpRegle;
      motif = "imposee par le parametre";
     }
   else
      if(!plausible)
        {
         g_regle = REGLE_NEW_YORK_7;
         motif = "par defaut : le decalage n'a pas pu etre mesure";
        }
      else
         if(mesure == ny)
           {
            g_regle = REGLE_NEW_YORK_7;
            motif = "le decalage mesure est celui de New York + 7 h";
           }
         else
            if(mesure == eu)
              {
               g_regle = REGLE_EUROPE_EST;
               motif = "le decalage mesure est celui de l'Europe de l'Est, pas celui de New York + 7 h";
              }
            else
              {
               g_regle = REGLE_FIXE;
               g_decalageFixe = mesure;
               motif = "aucune regle connue ne donne le decalage mesure : decalage fixe, faux de l'autre cote d'un changement d'heure";
              }
   int applique = DecalageAUtc(gmt,g_regle);
   j.Objet("horloge");
   j.Brut("heure_serveur",Iso(serveur));
   j.Brut("heure_gmt",Iso(gmt));
   j.Brut("heure_derniere_cotation",Iso((long)TimeCurrent()));
   if(plausible)
     {
      j.Entier("decalage_brut_s",brut);
      j.Entier("decalage_mesure_s",mesure);
     }
   else
     {
      j.Nul("decalage_brut_s");
      j.Nul("decalage_mesure_s");
     }
   j.Texte("regle",EnumToString(g_regle));
   j.Texte("regle_motif",motif);
   j.Entier("decalage_applique_s",applique);
   if(plausible)
      j.Logique("regle_confirmee_maintenant",applique == mesure);
   else
      j.Nul("regle_confirmee_maintenant");
   j.Logique("regles_identiques_maintenant",ny == eu);
   j.FinObjet();
   PrintFormat("ScalpIA mesure | horloge | regle %s (%s), decalage applique %d s",EnumToString(g_regle),motif,applique);
   if(plausible && applique != mesure)
      PrintFormat("ScalpIA mesure | horloge | ATTENTION : decalage mesure %d s, decalage applique %d s",mesure,applique);
  }

//+------------------------------------------------------------------+
//| Compte et terminal                                               |
//+------------------------------------------------------------------+
void EcrireCompte(CJson &j,const bool connecte)
  {
   j.Objet("compte");
   if(!connecte)
     {
      //--- sans connexion MT5 rend des valeurs par defaut qui ne sont celles d'aucun compte
      string cles[] = {"societe","serveur","type","devise","devise_decimales","levier","mode_marge","appel_de_marge","stop_out",
                       "stop_out_mode","ordres_en_attente_max","trading_autorise","experts_autorises","couverture_autorisee","fermeture_fifo"
                      };
      for(int i = 0; i < ArraySize(cles); i++)
         j.Nul(cles[i]);
      j.FinObjet();
      return;
     }
   j.Texte("societe",AccountInfoString(ACCOUNT_COMPANY));
   j.Texte("serveur",AccountInfoString(ACCOUNT_SERVER));
   ENUM_ACCOUNT_TRADE_MODE type = (ENUM_ACCOUNT_TRADE_MODE)AccountInfoInteger(ACCOUNT_TRADE_MODE);
   string nomType = "inconnu";
   switch(type)
     {
      case ACCOUNT_TRADE_MODE_DEMO:    nomType = "demo";     break;
      case ACCOUNT_TRADE_MODE_CONTEST: nomType = "concours"; break;
      case ACCOUNT_TRADE_MODE_REAL:    nomType = "reel";     break;
     }
   j.Texte("type",nomType);
   j.Texte("devise",AccountInfoString(ACCOUNT_CURRENCY));
   j.Entier("devise_decimales",AccountInfoInteger(ACCOUNT_CURRENCY_DIGITS));
   j.Entier("levier",AccountInfoInteger(ACCOUNT_LEVERAGE));
   j.Texte("mode_marge",EnumToString((ENUM_ACCOUNT_MARGIN_MODE)AccountInfoInteger(ACCOUNT_MARGIN_MODE)));
   j.Nombre("appel_de_marge",AccountInfoDouble(ACCOUNT_MARGIN_SO_CALL));
   j.Nombre("stop_out",AccountInfoDouble(ACCOUNT_MARGIN_SO_SO));
   ENUM_ACCOUNT_STOPOUT_MODE so = (ENUM_ACCOUNT_STOPOUT_MODE)AccountInfoInteger(ACCOUNT_MARGIN_SO_MODE);
   j.Texte("stop_out_mode",so == ACCOUNT_STOPOUT_MODE_PERCENT ? "pourcent" : "argent");
   j.Entier("ordres_en_attente_max",AccountInfoInteger(ACCOUNT_LIMIT_ORDERS));
   j.Logique("trading_autorise",AccountInfoInteger(ACCOUNT_TRADE_ALLOWED) != 0);
   j.Logique("experts_autorises",AccountInfoInteger(ACCOUNT_TRADE_EXPERT) != 0);
   j.Logique("couverture_autorisee",AccountInfoInteger(ACCOUNT_HEDGE_ALLOWED) != 0);
   j.Logique("fermeture_fifo",AccountInfoInteger(ACCOUNT_FIFO_CLOSE) != 0);
   j.FinObjet();
  }

void EcrireTerminal(CJson &j,const bool connecte)
  {
   j.Objet("terminal");
   j.Entier("build",TerminalInfoInteger(TERMINAL_BUILD));
   j.Logique("connecte",connecte);
   int ping = TerminalInfoInteger(TERMINAL_PING_LAST);             // en microsecondes
   if(connecte && ping > 0)
      j.Nombre("ping_ms",(double)ping / 1000.0);
   else
      j.Nul("ping_ms");
   j.Logique("algo_trading_autorise",TerminalInfoInteger(TERMINAL_TRADE_ALLOWED) != 0);
   j.Logique("serveur_virtuel_metaquotes",TerminalInfoInteger(TERMINAL_VPS) != 0);
   j.Entier("memoire_libre_mo",TerminalInfoInteger(TERMINAL_MEMORY_AVAILABLE));
   j.FinObjet();
  }

//+------------------------------------------------------------------+
//| Recherche du vrai nom d'un indice chez le courtier               |
//+------------------------------------------------------------------+
bool EstChiffre(const ushort c)    { return(c >= 48 && c <= 57); }
bool EstMajuscule(const ushort c)  { return(c >= 65 && c <= 90); }

//--- "nom" est-il "base" avec un prefixe ou un suffixe ? (NAS100.r, NAS100m, #NAS100, FM.NAS100 : oui ;
//    US5000 pour US500, DE35 pour E35 : non)
bool EstVariante(const string nom,const string base)
  {
   string n = nom, b = base;
   StringToUpper(n);
   StringToUpper(b);
   int lb = StringLen(b);
   int p = StringFind(n,b);
   while(p >= 0)
     {
      bool avantOk = (p == 0);
      if(!avantOk)
        {
         ushort c = StringGetCharacter(nom,p - 1);
         avantOk = !EstChiffre(c) && !EstMajuscule(c);
        }
      bool apresOk = (p + lb >= StringLen(n)) || !EstChiffre(StringGetCharacter(n,p + lb));
      if(avantOk && apresOk)
         return(true);
      p = StringFind(n,b,p + 1);
     }
   return(false);
  }

//--- rend le nom retenu ("" si absent) ; "trouves" recoit tous les noms qui correspondent
string TrouverSymbole(const string demande,string &trouves[])
  {
   string noms[];
   int nb = StringSplit(demande,'|',noms);
   ArrayResize(trouves,0);
   string choix = "";
   int meilleur = -1;
   int total = SymbolsTotal(false);
   for(int i = 0; i < total; i++)
     {
      string s = SymbolName(i,false);
      if(StringLen(s) == 0)
         continue;
      int note = -1;
      for(int k = 0; k < nb; k++)
        {
         if(StringLen(noms[k]) == 0)
            continue;
         if(s == noms[k])
            note = MathMax(note,1000 - k);                         // nom exact
         else
            if(EstVariante(s,noms[k]))
               note = MathMax(note,500 - k - 5 * MathMin(40,StringLen(s) - StringLen(noms[k])));
        }
      if(note < 0)
         continue;
      int n = ArraySize(trouves);
      if(ArrayResize(trouves,n + 1,8) == n + 1)
         trouves[n] = s;
      long mode = 0;
      if(SymbolInfoInteger(s,SYMBOL_TRADE_MODE,mode) && mode == (long)SYMBOL_TRADE_MODE_FULL)
         note += 2000;                                              // un symbole negociable passe d'abord
      if(note > meilleur)
        {
         meilleur = note;
         choix = s;
        }
     }
   return(choix);
  }

//+------------------------------------------------------------------+
//| Proprietes d'un symbole                                          |
//+------------------------------------------------------------------+
double g_dernierDouble = 0.0;    // derniere valeur lue par EcrireDouble
long   g_dernierEntier = 0;      // derniere valeur lue par EcrireEntier

bool EcrireDouble(CJson &j,const string cle,const string sym,const ENUM_SYMBOL_INFO_DOUBLE p)
  {
   double v = 0.0;
   g_dernierDouble = 0.0;
   ResetLastError();
   if(!SymbolInfoDouble(sym,p,v))
     {
      j.Nul(cle);
      NoterErreur(sym,EnumToString(p),GetLastError());
      return(false);
     }
   g_dernierDouble = v;
   j.Nombre(cle,v);
   return(true);
  }

bool LireEntier(const string sym,const ENUM_SYMBOL_INFO_INTEGER p)
  {
   long v = 0;
   g_dernierEntier = 0;
   ResetLastError();
   if(!SymbolInfoInteger(sym,p,v))
     {
      NoterErreur(sym,EnumToString(p),GetLastError());
      return(false);
     }
   g_dernierEntier = v;
   return(true);
  }

void EcrireEntier(CJson &j,const string cle,const string sym,const ENUM_SYMBOL_INFO_INTEGER p)
  {
   if(LireEntier(sym,p))
      j.Entier(cle,g_dernierEntier);
   else
      j.Nul(cle);
  }

void EcrireTexte(CJson &j,const string cle,const string sym,const ENUM_SYMBOL_INFO_STRING p)
  {
   string v = "";
   ResetLastError();
   if(SymbolInfoString(sym,p,v))
      j.Texte(cle,v);
   else
     {
      j.Nul(cle);
      NoterErreur(sym,EnumToString(p),GetLastError());
     }
  }

void AjouterDrapeau(string &liste,const long valeur,const long bit,const string nom)
  {
   if((valeur & bit) != bit)
      return;
   if(StringLen(liste) > 0)
      liste += ", ";
   liste += Guillemets(nom);
  }

void EcrireFiche(CJson &j,const string sym)
  {
   j.Objet("fiche");
   EcrireTexte(j,"description",sym,SYMBOL_DESCRIPTION);
   EcrireTexte(j,"chemin",sym,SYMBOL_PATH);
   EcrireTexte(j,"devise_base",sym,SYMBOL_CURRENCY_BASE);
   EcrireTexte(j,"devise_profit",sym,SYMBOL_CURRENCY_PROFIT);
   EcrireTexte(j,"devise_marge",sym,SYMBOL_CURRENCY_MARGIN);
   EcrireEntier(j,"decimales",sym,SYMBOL_DIGITS);
   EcrireDouble(j,"point",sym,SYMBOL_POINT);
   EcrireDouble(j,"tick_taille",sym,SYMBOL_TRADE_TICK_SIZE);
   EcrireDouble(j,"tick_valeur",sym,SYMBOL_TRADE_TICK_VALUE);
   EcrireDouble(j,"tick_valeur_profit",sym,SYMBOL_TRADE_TICK_VALUE_PROFIT);
   EcrireDouble(j,"tick_valeur_perte",sym,SYMBOL_TRADE_TICK_VALUE_LOSS);
   EcrireDouble(j,"taille_contrat",sym,SYMBOL_TRADE_CONTRACT_SIZE);
   EcrireDouble(j,"lot_min",sym,SYMBOL_VOLUME_MIN);
   EcrireDouble(j,"pas_lot",sym,SYMBOL_VOLUME_STEP);
   EcrireDouble(j,"lot_max",sym,SYMBOL_VOLUME_MAX);
   EcrireDouble(j,"volume_limite",sym,SYMBOL_VOLUME_LIMIT);
   EcrireEntier(j,"stops_level_points",sym,SYMBOL_TRADE_STOPS_LEVEL);
   EcrireEntier(j,"freeze_level_points",sym,SYMBOL_TRADE_FREEZE_LEVEL);

   if(LireEntier(sym,SYMBOL_TRADE_CALC_MODE))
      j.Texte("mode_calcul",EnumToString((ENUM_SYMBOL_CALC_MODE)g_dernierEntier));
   else
      j.Nul("mode_calcul");
   if(LireEntier(sym,SYMBOL_TRADE_EXEMODE))
      j.Texte("mode_execution",EnumToString((ENUM_SYMBOL_TRADE_EXECUTION)g_dernierEntier));
   else
      j.Nul("mode_execution");
   if(LireEntier(sym,SYMBOL_TRADE_MODE))
      j.Texte("mode_trading",EnumToString((ENUM_SYMBOL_TRADE_MODE)g_dernierEntier));
   else
      j.Nul("mode_trading");

   string l = "";
   if(LireEntier(sym,SYMBOL_FILLING_MODE))
     {
      long v = g_dernierEntier;
      AjouterDrapeau(l,v,SYMBOL_FILLING_FOK,"FOK");
      AjouterDrapeau(l,v,SYMBOL_FILLING_IOC,"IOC");
      AjouterDrapeau(l,v,SYMBOL_FILLING_BOC,"BOC");
      j.Entier("remplissage_code",v);
      j.Brut("remplissage","[" + l + "]");
     }
   else
     {
      j.Nul("remplissage_code");
      j.Nul("remplissage");
     }
   l = "";
   if(LireEntier(sym,SYMBOL_ORDER_MODE))
     {
      long v = g_dernierEntier;
      AjouterDrapeau(l,v,SYMBOL_ORDER_MARKET,"MARKET");
      AjouterDrapeau(l,v,SYMBOL_ORDER_LIMIT,"LIMIT");
      AjouterDrapeau(l,v,SYMBOL_ORDER_STOP,"STOP");
      AjouterDrapeau(l,v,SYMBOL_ORDER_STOP_LIMIT,"STOP_LIMIT");
      AjouterDrapeau(l,v,SYMBOL_ORDER_SL,"SL");
      AjouterDrapeau(l,v,SYMBOL_ORDER_TP,"TP");
      AjouterDrapeau(l,v,SYMBOL_ORDER_CLOSEBY,"CLOSEBY");
      j.Entier("ordres_code",v);
      j.Brut("ordres","[" + l + "]");
     }
   else
     {
      j.Nul("ordres_code");
      j.Nul("ordres");
     }
   l = "";
   if(LireEntier(sym,SYMBOL_EXPIRATION_MODE))
     {
      long v = g_dernierEntier;
      AjouterDrapeau(l,v,SYMBOL_EXPIRATION_GTC,"GTC");
      AjouterDrapeau(l,v,SYMBOL_EXPIRATION_DAY,"DAY");
      AjouterDrapeau(l,v,SYMBOL_EXPIRATION_SPECIFIED,"SPECIFIED");
      AjouterDrapeau(l,v,SYMBOL_EXPIRATION_SPECIFIED_DAY,"SPECIFIED_DAY");
      j.Entier("expiration_code",v);
      j.Brut("expiration","[" + l + "]");
     }
   else
     {
      j.Nul("expiration_code");
      j.Nul("expiration");
     }
   if(LireEntier(sym,SYMBOL_ORDER_GTC_MODE))
      j.Texte("duree_des_ordres",EnumToString((ENUM_SYMBOL_ORDER_GTC_MODE)g_dernierEntier));
   else
      j.Nul("duree_des_ordres");
   if(LireEntier(sym,SYMBOL_SPREAD_FLOAT))
      j.Logique("spread_flottant",g_dernierEntier != 0);
   else
      j.Nul("spread_flottant");
   if(LireEntier(sym,SYMBOL_CUSTOM))
      j.Logique("symbole_personnalise",g_dernierEntier != 0);
   else
      j.Nul("symbole_personnalise");
   j.FinObjet();
  }

void EcrireSwaps(CJson &j,const string sym)
  {
   j.Objet("swaps");
   if(LireEntier(sym,SYMBOL_SWAP_MODE))
      j.Texte("mode",EnumToString((ENUM_SYMBOL_SWAP_MODE)g_dernierEntier));
   else
      j.Nul("mode");
   EcrireDouble(j,"long",sym,SYMBOL_SWAP_LONG);
   EcrireDouble(j,"court",sym,SYMBOL_SWAP_SHORT);
   if(LireEntier(sym,SYMBOL_SWAP_ROLLOVER3DAYS))
      j.Entier("jour_triple",g_dernierEntier);          // 0 = dimanche ... 6 = samedi
   else
      j.Nul("jour_triple");
   j.Objet("coefficients");                             // nombre de nuits facturees, par jour
   EcrireDouble(j,"0",sym,SYMBOL_SWAP_SUNDAY);
   EcrireDouble(j,"1",sym,SYMBOL_SWAP_MONDAY);
   EcrireDouble(j,"2",sym,SYMBOL_SWAP_TUESDAY);
   EcrireDouble(j,"3",sym,SYMBOL_SWAP_WEDNESDAY);
   EcrireDouble(j,"4",sym,SYMBOL_SWAP_THURSDAY);
   EcrireDouble(j,"5",sym,SYMBOL_SWAP_FRIDAY);
   EcrireDouble(j,"6",sym,SYMBOL_SWAP_SATURDAY);
   j.FinObjet();
   j.FinObjet();
  }

void EcrireMarge(CJson &j,const string cle,const string sym,const ENUM_ORDER_TYPE type,const double lots,const double prix)
  {
   double m = 0.0;
   if(lots <= 0.0 || prix <= 0.0)
     {
      j.Nul(cle);
      return;
     }
   ResetLastError();
   if(OrderCalcMargin(type,sym,lots,prix,m))
      j.Nombre(cle,m);
   else
     {
      j.Nul(cle);
      NoterErreur(sym,"OrderCalcMargin " + cle,GetLastError());
     }
  }

void EcrireValeurPoint(CJson &j,const string cle,const string sym,const ENUM_ORDER_TYPE type,const double prix,const double point)
  {
   double p = 0.0;
   if(prix <= 0.0 || point <= 0.0)
     {
      j.Nul(cle);
      return;
     }
   //--- on mesure un grand mouvement puis on divise : pour un seul point le resultat serait arrondi au centime
   ResetLastError();
   if(OrderCalcProfit(type,sym,1.0,prix,prix + DEPLACEMENT_POINTS * point,p))
      j.Nombre(cle,MathAbs(p) / DEPLACEMENT_POINTS);
   else
     {
      j.Nul(cle);
      NoterErreur(sym,"OrderCalcProfit " + cle,GetLastError());
     }
  }

void EcrireTaux(CJson &j,const string cle,const string sym,const ENUM_ORDER_TYPE type)
  {
   double initial = 0.0, maintien = 0.0;
   ResetLastError();
   if(SymbolInfoMarginRate(sym,type,initial,maintien))
      j.Brut(cle,"[" + TexteNombre(initial) + ", " + TexteNombre(maintien) + "]");
   else
     {
      j.Nul(cle);
      NoterErreur(sym,"SymbolInfoMarginRate " + cle,GetLastError());
     }
  }

void EcrireMarges(CJson &j,const string sym,const MqlTick &t)
  {
   double lotMin = SymbolInfoDouble(sym,SYMBOL_VOLUME_MIN);
   double point  = SymbolInfoDouble(sym,SYMBOL_POINT);
   j.Objet("marges");
   EcrireDouble(j,"initiale",sym,SYMBOL_MARGIN_INITIAL);
   EcrireDouble(j,"maintien",sym,SYMBOL_MARGIN_MAINTENANCE);
   EcrireDouble(j,"couverte",sym,SYMBOL_MARGIN_HEDGED);
   EcrireTaux(j,"taux_achat",sym,ORDER_TYPE_BUY);
   EcrireTaux(j,"taux_vente",sym,ORDER_TYPE_SELL);
   EcrireMarge(j,"achat_1_lot",sym,ORDER_TYPE_BUY,1.0,t.ask);
   EcrireMarge(j,"vente_1_lot",sym,ORDER_TYPE_SELL,1.0,t.bid);
   EcrireMarge(j,"achat_lot_min",sym,ORDER_TYPE_BUY,lotMin,t.ask);
   EcrireMarge(j,"vente_lot_min",sym,ORDER_TYPE_SELL,lotMin,t.bid);
   EcrireValeurPoint(j,"valeur_point_achat_1_lot",sym,ORDER_TYPE_BUY,t.ask,point);
   EcrireValeurPoint(j,"valeur_point_vente_1_lot",sym,ORDER_TYPE_SELL,t.bid,point);
   j.FinObjet();
  }

//--- une liste de seances par jour, 0 = dimanche ... 6 = samedi
void EcrireSeances(CJson &j,const string cle,const string sym,const bool trading)
  {
   j.Objet(cle);
   for(int jour = 0; jour < 7; jour++)
     {
      string l = "";
      for(uint k = 0; k < 24; k++)
        {
         datetime de = 0, a = 0;
         bool ok = trading ? SymbolInfoSessionTrade(sym,(ENUM_DAY_OF_WEEK)jour,k,de,a)
                   : SymbolInfoSessionQuote(sym,(ENUM_DAY_OF_WEEK)jour,k,de,a);
         if(!ok)
            break;                                    // plus de seance ce jour-la
         int debut = (int)((long)de % JOUR_S);
         int fin   = (int)((long)a % JOUR_S);
         if(fin == 0 && (long)a != (long)de)
            fin = JOUR_S;                             // fin a minuit : 24:00
         if(k > 0)
            l += ", ";
         l += "[" + HeureMinute(debut / 60) + ", " + HeureMinute(fin / 60) + "]";
        }
      j.Brut(IntegerToString(jour),"[" + l + "]");
     }
   j.FinObjet();
  }

void EcrireDernierTick(CJson &j,const string sym,const MqlTick &t,const bool lu)
  {
   j.Objet("dernier_tick");
   if(lu)
     {
      j.Nombre("bid",t.bid);
      j.Nombre("ask",t.ask);
      j.Brut("heure_serveur",Iso(t.time_msc / 1000));
     }
   else
     {
      j.Nul("bid");
      j.Nul("ask");
      j.Nul("heure_serveur");
     }
   EcrireEntier(j,"spread_points",sym,SYMBOL_SPREAD);
   j.FinObjet();
  }

//+------------------------------------------------------------------+
//| Ticks : spreads par heure, silences, fenetres observees          |
//+------------------------------------------------------------------+
struct Silence
  {
   long              debut;     // dernier tick avant le silence (ms, heure du serveur)
   long              fin;       // premier tick apres
  };

int     g_histo[NB_LIGNES * NB_CASES];
long    g_nb[NB_LIGNES];
double  g_somme[NB_LIGNES];
int     g_min[NB_LIGNES];
int     g_max[NB_LIGNES];
long    g_heures[NB_LIGNES];       // nombre d'heures distinctes ou au moins un tick est arrive
long    g_minutes[NB_LIGNES];      // idem en minutes
int     g_occupation[7 * 1440];    // nombre de jours ou la minute a eu au moins un tick
int     g_joursVus[7];             // nombre de jours cotes, par jour de semaine
Silence g_silences[7 * SILENCES_GARDES];
long    g_unilateraux, g_negatifs, g_nuls, g_retenus;

void RemettreAZero()
  {
   ArrayInitialize(g_histo,0);
   ArrayInitialize(g_nb,0);
   ArrayInitialize(g_somme,0.0);
   ArrayInitialize(g_min,INT_MAX);
   ArrayInitialize(g_max,0);
   ArrayInitialize(g_heures,0);
   ArrayInitialize(g_minutes,0);
   ArrayInitialize(g_occupation,0);
   ArrayInitialize(g_joursVus,0);
   for(int i = 0; i < 7 * SILENCES_GARDES; i++)
     {
      g_silences[i].debut = 0;
      g_silences[i].fin = 0;
     }
   g_unilateraux = 0;
   g_negatifs = 0;
   g_nuls = 0;
   g_retenus = 0;
  }

int JourSemaine(const long secondes) { return((int)((secondes / JOUR_S + 4) % 7)); }

//--- garde les plus longs silences, ranges par le jour ou ils commencent
void NoterSilence(const long debut,const long fin)
  {
   if(fin - debut < SILENCE_MIN_MS)
      return;
   int base = JourSemaine(debut / 1000) * SILENCES_GARDES;
   int k = SILENCES_GARDES - 1;
   if(fin - debut <= g_silences[base + k].fin - g_silences[base + k].debut)
      return;
   while(k > 0 && fin - debut > g_silences[base + k - 1].fin - g_silences[base + k - 1].debut)
     {
      g_silences[base + k] = g_silences[base + k - 1];
      k--;
     }
   g_silences[base + k].debut = debut;
   g_silences[base + k].fin = fin;
  }

void CompterSpread(const int ligne,const int points,const bool nouvelleHeure,const bool nouvelleMinute)
  {
   g_histo[ligne * NB_CASES + MathMin(points,NB_CASES - 1)]++;
   g_nb[ligne]++;
   g_somme[ligne] += (double)points;
   if(points < g_min[ligne])
      g_min[ligne] = points;
   if(points > g_max[ligne])
      g_max[ligne] = points;
   if(nouvelleHeure)
      g_heures[ligne]++;
   if(nouvelleMinute)
      g_minutes[ligne]++;
  }

//--- traite les ticks d'une journee du serveur ; "premier" et "dernier" : bornes des ticks utilisables
bool TraiterJour(const MqlTick &t[],const int n,const double point,long &premier,long &dernier)
  {
   long minutePrec = -1, heurePrec = -1;
   int  decalage = 0;
   premier = 0;
   dernier = 0;
   for(int i = 0; i < n; i++)
     {
      if(t[i].bid <= 0.0 || t[i].ask <= 0.0)
        {
         g_unilateraux++;
         continue;
        }
      long ms = t[i].time_msc;
      if(premier == 0)
         premier = ms;
      else
         NoterSilence(dernier,ms);
      dernier = ms;
      long minute = ms / 60000;
      long heure  = ms / 3600000;
      bool nm = (minute != minutePrec);
      bool nh = (heure != heurePrec);
      if(nm)
        {
         g_occupation[JourSemaine(ms / 1000) * 1440 + (int)(minute % 1440)]++;
         decalage = DecalageAuServeur(ms / 1000);
        }
      minutePrec = minute;
      heurePrec = heure;
      int points = (int)MathRound((t[i].ask - t[i].bid) / point);
      if(points < 0)
        {
         g_negatifs++;
         continue;
        }
      if(points == 0)
         g_nuls++;
      g_retenus++;
      CompterSpread((int)(heure % 24),points,nh,nm);
      CompterSpread(24 + (int)(((ms - (long)decalage * 1000) / 3600000) % 24),points,nh,nm);
     }
   if(premier > 0)
      g_joursVus[JourSemaine(premier / 1000)]++;
   return(premier > 0);
  }

//--- plus petit spread (en points) tel qu'au moins "part" des ticks soient en dessous ou egaux
double Centile(const int ligne,const double part)
  {
   if(g_nb[ligne] <= 0)
      return(0.0);
   double cible = part * (double)g_nb[ligne];
   double cumul = 0.0;
   for(int k = 0; k < NB_CASES - 1; k++)
     {
      cumul += (double)g_histo[ligne * NB_CASES + k];
      if(cumul >= cible)
         return((double)k);
     }
   return((double)g_max[ligne]);
  }

void EcrireLignes(CJson &j,const string cle,const int debut,const double point)
  {
   j.Objet(cle);
   for(int h = 0; h < 24; h++)
     {
      int l = debut + h;
      string nom = IntegerToString(h);
      if(g_nb[l] <= 0)
        {
         j.Nul(nom);
         continue;
        }
      string s = "{\"ticks\": " + IntegerToString(g_nb[l]);
      s += ", \"moyen\": "   + TexteNombre(NormalizeDouble(point * g_somme[l] / (double)g_nb[l],8));
      s += ", \"median\": "  + TexteNombre(NormalizeDouble(point * Centile(l,0.50),8));
      s += ", \"minimum\": " + TexteNombre(NormalizeDouble(point * (double)g_min[l],8));
      s += ", \"maximum\": " + TexteNombre(NormalizeDouble(point * (double)g_max[l],8));
      s += ", \"p95\": "     + TexteNombre(NormalizeDouble(point * Centile(l,0.95),8));
      s += ", \"heures_cotees\": " + IntegerToString(g_heures[l]);
      s += ", \"minutes_cotees\": " + IntegerToString(g_minutes[l]);
      if(g_heures[l] > 0)
         s += ", \"ticks_par_minute\": " + TexteNombre(NormalizeDouble((double)g_nb[l] / (60.0 * (double)g_heures[l]),3));
      else
         s += ", \"ticks_par_minute\": null";
      j.Brut(nom,s + "}");
     }
   j.FinObjet();
  }

//--- fenetres [debut, fin[ ou des ticks sont arrives, tous jours mesures confondus, par jour de semaine
void EcrireFenetres(CJson &j)
  {
   j.Objet("fenetres_observees");
   for(int jour = 0; jour < 7; jour++)
     {
      string l = "";
      int debut = -1, derniere = -1;
      for(int m = 0; m <= 1440; m++)
        {
         bool occupee = (m < 1440) && g_occupation[jour * 1440 + m] > 0;
         if(occupee)
           {
            if(debut < 0)
               debut = m;
            derniere = m;
           }
         if(debut >= 0 && (m == 1440 || m - derniere > TROU_FENETRE_MIN))
           {
            if(StringLen(l) > 0)
               l += ", ";
            l += "[" + HeureMinute(debut) + ", " + HeureMinute(derniere + 1) + "]";
            debut = -1;
           }
        }
      j.Brut(IntegerToString(jour),"[" + l + "]");
     }
   j.FinObjet();
  }

void EcrireSilences(CJson &j)
  {
   j.Objet("silences");
   for(int jour = 0; jour < 7; jour++)
     {
      j.Liste(IntegerToString(jour));
      for(int k = 0; k < SILENCES_GARDES; k++)
        {
         Silence s = g_silences[jour * SILENCES_GARDES + k];
         if(s.fin <= s.debut)
            break;
         j.ElementBrut("{\"debut\": " + Iso(s.debut / 1000) + ", \"fin\": " + Iso(s.fin / 1000) +
                       ", \"minutes\": " + TexteNombre(NormalizeDouble((double)(s.fin - s.debut) / 60000.0,2)) + "}");
        }
      j.FinListe();
     }
   j.FinObjet();
  }

//--- lit [deMs, aMs] ; attend la synchronisation jusqu'a "limite" (temps ecoule du script, en ms)
//    rend le nombre de ticks, ou -1 ; "complet" = false si MT5 a signale une erreur jusqu'au bout
int LireTicks(const string sym,MqlTick &t[],const long deMs,const long aMs,const ulong limite,bool &complet,int &erreur)
  {
   int n = -1;
   int vides = 0, identiques = 0, nPrecedent = -1;
   complet = false;
   erreur = 0;
   while(!IsStopped())
     {
      ResetLastError();
      n = CopyTicksRange(sym,t,COPY_TICKS_ALL,(ulong)deMs,(ulong)aMs);
      erreur = (n < 0 || GetLastError() != 0) ? GetLastError() : 0;
      if(n > 0 && erreur == 0)
        {
         complet = true;
         return(n);
        }
      if(n == 0 && erreur == 0)
        {
         //--- vraiment vide, ou synchronisation pas encore commencee : on redemande deux fois
         vides++;
         if(vides >= 3)
           {
            complet = true;
            return(0);
           }
        }
      if(erreur == ERR_MARKET_UNKNOWN_SYMBOL || erreur == ERR_MARKET_NOT_SELECTED || erreur == ERR_NOT_ENOUGH_MEMORY)
         return(n);                                   // attendre n'y changerait rien
      if(n > 0)
        {
         //--- ticks recus mais erreur signalee (synchronisation en cours) : on insiste tant que le nombre augmente
         identiques = (n == nPrecedent) ? identiques + 1 : 0;
         nPrecedent = n;
         if(identiques >= 2)
            return(n);
        }
      if(TempsEcoule() >= limite)
         return(n);
      Sleep(vides > 0 && erreur == 0 ? 100 : 500);
     }
   return(n);
  }

//--- cherche en arriere, mois par mois, jusqu'ou le courtier garde des ticks (deux heures d'un mercredi par mois).
//    Demander une vieille date fait telecharger a MT5 tous les ticks depuis cette date : a ne faire qu'apres les mesures.
//    Rend l'objet JSON "premier_tick".
string SonderPremierTick(const string sym,const long maintenant,const ulong limite,const long premierLu)
  {
   string s = "{\n   \"premiere_barre_sur_le_serveur\": ";
   long serveurDebut = 0;
   ResetLastError();
   if(SeriesInfoInteger(sym,PERIOD_M1,SERIES_SERVER_FIRSTDATE,serveurDebut))
      s += Iso(serveurDebut);
   else
     {
      s += "null";
      NoterErreur(sym,"SERIES_SERVER_FIRSTDATE",GetLastError());
     }
   long plusAncien = premierLu;                       // au moins ce que la mesure des spreads a lu
   int  vides = 0, sondes = 0;
   string moisVide = "null";
   bool fini = false;
   MqlDateTime d;
   if(InpMoisSonde > 0 && TimeToStruct((datetime)maintenant,d))
     {
      int annee = d.year, mois = d.mon;
      for(int k = 0; k < InpMoisSonde && TempsEcoule() < limite && !IsStopped(); k++)
        {
         mois--;
         if(mois == 0)
           {
            mois = 12;
            annee--;
           }
         //--- deuxieme mercredi du mois (jamais un jour ferie), de 14:00 a 16:00, heure du serveur
         MqlDateTime m;
         ZeroMemory(m);
         m.year = annee;
         m.mon = mois;
         m.day = 1;
         long premier = (long)StructToTime(m);
         long jour = premier + ((3 - JourSemaine(premier) + 7) % 7 + 7) * JOUR_S;
         MqlTick t[];
         bool complet = false;
         int erreur = 0;
         int n = LireTicks(sym,t,(jour + 14 * 3600) * 1000,(jour + 16 * 3600) * 1000 - 1,limite,complet,erreur);
         sondes++;
         if(n > 0)
           {
            plusAncien = t[0].time_msc / 1000;
            vides = 0;
            moisVide = "null";
           }
         else
           {
            if(!complet)
               break;                                 // on ne conclut rien d'une lecture en erreur
            if(vides == 0)
               moisVide = StringFormat("\"%04d-%02d\"",annee,mois);
            vides++;
            if(vides >= 2)
              {
               fini = true;
               break;
              }
           }
        }
     }
   s += ",\n   \"plus_ancien_tick_vu\": " + Iso(plusAncien);
   s += ",\n   \"premier_mois_vide\": " + moisVide;
   s += ",\n   \"mois_sondes\": " + IntegerToString(sondes);
   s += ",\n   \"limite_trouvee\": " + (fini ? "true" : "false");
   s += ",\n   \"precision\": \"au mois pres : un sondage par mois ; ExporterTicks donne la date exacte\"\n  }";
   return(s);
  }

//--- mesure des ticks d'un symbole ; "limite" : temps ecoule du script a ne pas depasser
void MesurerTicks(CJson &j,const string sym,const long maintenant,const ulong limite,string &resume,long &premierLu)
  {
   RemettreAZero();
   double point = SymbolInfoDouble(sym,SYMBOL_POINT);
   j.Objet("ticks");
   j.Entier("jours_demandes",InpJours);
   int  joursLus = 0, joursIncomplets = 0, joursCotes = 0;
   long premierTick = 0, dernierTick = 0, total = 0;
   long suivant = 0;                                  // premier tick du jour d'apres (0 = inconnu)
   bool interrompu = false;
   if(point > 0.0)
     {
      long aujourdhui = maintenant / JOUR_S;
      for(int k = 0; k < MathMax(1,InpJours); k++)
        {
         if(IsStopped() || TempsEcoule() >= limite)
           {
            interrompu = true;
            break;
           }
         long debut = (aujourdhui - k) * JOUR_S * 1000;
         MqlTick t[];
         bool complet = false;
         int erreur = 0;
         int n = LireTicks(sym,t,debut,debut + (long)JOUR_S * 1000 - 1,limite,complet,erreur);
         if(!complet)
           {
            joursIncomplets++;
            //--- le nombre de ticks recus va au journal seulement : dans le fichier, une longue suite de chiffres serait
            //    prise pour un numero de compte par le lecteur
            NoterErreur(sym,"CopyTicksRange, jour " + TimeToString((datetime)(debut / 1000),TIME_DATE),erreur);
            PrintFormat("ScalpIA mesure | %s | %d ticks recus ce jour-la",sym,n);
           }
         joursLus++;
         if(n <= 0)
           {
            if(!complet)
               suivant = 0;                           // trou de lecture : ne pas le prendre pour un silence
            continue;
           }
         total += n;
         long premier = 0, dernier = 0;
         if(!TraiterJour(t,n,point,premier,dernier))
           {
            if(!complet)
               suivant = 0;
            continue;
           }
         joursCotes++;
         if(dernierTick == 0)
            dernierTick = dernier;
         premierTick = premier;
         if(suivant > 0 && complet)
            NoterSilence(dernier,suivant);
         suivant = complet ? premier : 0;             // debut de journee peut-etre manquant : pas de silence avec la veille
        }
     }
   premierLu = premierTick / 1000;
   j.Entier("jours_lus",joursLus);
   j.Entier("jours_cotes",joursCotes);
   j.Entier("jours_incomplets",joursIncomplets);
   j.Logique("interrompu",interrompu);
   j.Brut("premier_tick_lu",Iso(premierTick / 1000));
   j.Brut("dernier_tick_lu",Iso(dernierTick / 1000));
   j.Entier("ticks_lus",total);
   j.Entier("ticks_retenus",g_retenus);
   j.Entier("ticks_sans_bid_ou_ask",g_unilateraux);
   j.Entier("spreads_negatifs",g_negatifs);
   j.Entier("spreads_nuls",g_nuls);
   j.Texte("unite_des_spreads","unite de prix de l'indice (pas des points MT5)");
   EcrireLignes(j,"par_heure_serveur",0,point);
   EcrireLignes(j,"par_heure_utc",24,point);
   j.Objet("jours_cotes_par_jour_de_semaine");
   for(int d = 0; d < 7; d++)
      j.Entier(IntegerToString(d),g_joursVus[d]);
   j.FinObjet();
   EcrireFenetres(j);
   EcrireSilences(j);
   j.FinObjet();
   double somme = 0.0;
   for(int h = 0; h < 24; h++)
      somme += g_somme[h];
   resume = StringFormat("%I64d ticks sur %d jours cotes",total,joursCotes);
   if(g_retenus > 0)
      resume += ", spread moyen " + TexteNombre(NormalizeDouble(point * somme / (double)g_retenus,4));
   if(interrompu)
      resume += " (interrompu : temps ecoule)";
  }

//+------------------------------------------------------------------+
//| Un indice                                                        |
//+------------------------------------------------------------------+
//--- ce qui reste a faire pour un indice quand tous sont mesures : le sondage du premier tick, puis les erreurs
struct AFinir
  {
   string            sym;             // vide si l'indice est absent
   bool              ajoute;          // a retirer de l'Observation du marche a la fin
   long              premierLu;       // premier tick lu par la mesure (secondes)
   string            erreurs;         // elements JSON
  };

string Repere(const string quoi,const int rang) { return("@" + quoi + "_" + IntegerToString(rang) + "@"); }

bool MesurerIndice(CJson &j,const string demande,const int rang,const int nbIndices,AFinir &reste)
  {
   reste.sym = "";
   reste.ajoute = false;
   reste.premierLu = 0;
   reste.erreurs = "";
   string base = demande;
   int barre = StringFind(base,"|");
   if(barre > 0)
      base = StringSubstr(base,0,barre);
   string trouves[];
   string sym = TrouverSymbole(demande,trouves);
   j.Objet(base);
   j.Texte("statut",StringLen(sym) > 0 ? "trouve" : "absent");
   j.Liste("noms_correspondants");
   for(int i = 0; i < ArraySize(trouves); i++)
     {
      long mode = 0;
      string texteMode = "null";
      if(SymbolInfoInteger(trouves[i],SYMBOL_TRADE_MODE,mode))
         texteMode = Guillemets(EnumToString((ENUM_SYMBOL_TRADE_MODE)mode));
      j.ElementBrut("{\"nom\": " + Guillemets(trouves[i]) + ", \"mode_trading\": " + texteMode + "}");
     }
   j.FinListe();
   if(StringLen(sym) == 0)
     {
      j.Nul("symbole");
      j.Brut("erreurs",Repere("ERREURS",rang));
      ViderErreurs(reste.erreurs);
      j.FinObjet();
      PrintFormat("ScalpIA mesure | %s | ABSENT de la liste des symboles du courtier",base);
      return(false);
     }
   j.Texte("symbole",sym);

   //--- mettre le symbole dans l'Observation du marche s'il n'y est pas
   long dejaLa = 0;
   bool ajoute = false;
   if(!SymbolInfoInteger(sym,SYMBOL_SELECT,dejaLa))
      dejaLa = 0;
   if(dejaLa == 0)
     {
      ResetLastError();
      ajoute = SymbolSelect(sym,true);
      if(!ajoute)
         NoterErreur(sym,"SymbolSelect",GetLastError());
     }

   //--- attendre un prix (10 secondes au plus)
   MqlTick t;
   ZeroMemory(t);
   bool lu = false;
   ulong debut = GetTickCount64();
   while(!IsStopped())
     {
      ResetLastError();
      lu = SymbolInfoTick(sym,t) && t.time_msc > 0 && t.bid > 0.0 && t.ask > 0.0;
      if(lu || GetTickCount64() - debut >= 10000)
         break;
      Sleep(100);
     }
   if(!lu)
      NoterErreur(sym,"SymbolInfoTick (aucun prix en 10 s)",GetLastError());

   EcrireFiche(j,sym);
   EcrireMarges(j,sym,t);
   EcrireSwaps(j,sym);
   EcrireSeances(j,"seances_cotation",sym,false);
   EcrireSeances(j,"seances_trading",sym,true);
   EcrireDernierTick(j,sym,t,lu);

   //--- le temps restant est partage entre les indices restants ; un indice rapide laisse son temps aux autres
   long maintenant = (long)TimeTradeServer();
   if(t.time_msc / 1000 > maintenant)
      maintenant = t.time_msc / 1000;
   ulong ecoule = TempsEcoule();
   ulong dispo  = TempsMax() > ecoule ? TempsMax() - ecoule : 0;
   ulong part   = dispo / (ulong)MathMax(1,nbIndices - rang);
   string resume = "";
   MesurerTicks(j,sym,maintenant,ecoule + part,resume,reste.premierLu);
   j.Brut("premier_tick",Repere("PREMIER_TICK",rang));        // rempli par FinirIndice
   j.Brut("erreurs",Repere("ERREURS",rang));
   j.FinObjet();
   reste.sym = sym;
   reste.ajoute = ajoute;
   ViderErreurs(reste.erreurs);
   PrintFormat("ScalpIA mesure | %s | symbole %s, lot min %s, pas %s, stops level %d points, %s",base,sym,
               TexteNombre(SymbolInfoDouble(sym,SYMBOL_VOLUME_MIN)),TexteNombre(SymbolInfoDouble(sym,SYMBOL_VOLUME_STEP)),
               (int)SymbolInfoInteger(sym,SYMBOL_TRADE_STOPS_LEVEL),resume);
   return(true);
  }

//--- deuxieme passage : sonde le premier tick avec le temps qui reste et complete le texte du fichier
void FinirIndice(string &texte,AFinir &r,const int rang,const int nbIndices)
  {
   if(StringLen(r.sym) > 0)
     {
      ulong ecoule = TempsEcoule();
      ulong dispo  = TempsMax() > ecoule ? TempsMax() - ecoule : 0;
      string premier = SonderPremierTick(r.sym,(long)TimeTradeServer(),ecoule + dispo / (ulong)MathMax(1,nbIndices - rang),r.premierLu);
      if(StringReplace(texte,Repere("PREMIER_TICK",rang),premier) != 1)
         PrintFormat("ScalpIA mesure | %s | ERREUR : partie premier_tick non ecrite",r.sym);
      if(r.ajoute && !SymbolSelect(r.sym,false))
         PrintFormat("ScalpIA mesure | %s | n'a pas pu etre retire de l'Observation du marche (erreur %d, sans gravite)",r.sym,GetLastError());
     }
   ViderErreurs(r.erreurs);
   if(StringReplace(texte,Repere("ERREURS",rang),"[" + r.erreurs + "]") != 1)
      PrintFormat("ScalpIA mesure | %s | ERREUR : partie erreurs non ecrite",r.sym);
  }

//+------------------------------------------------------------------+
//| Ecriture du fichier : nom provisoire, puis renommage             |
//+------------------------------------------------------------------+
bool EcrireFichier(const string nom,const string contenu)
  {
   string provisoire = nom + ".tmp";
   ResetLastError();
   int h = FileOpen(provisoire,FILE_WRITE | FILE_TXT | FILE_ANSI,'\t',CP_UTF8);
   if(h == INVALID_HANDLE)
     {
      PrintFormat("ScalpIA mesure | ERREUR : impossible de creer MQL5\\Files\\%s (erreur %d)",provisoire,GetLastError());
      return(false);
     }
   int longueur = StringLen(contenu);
   bool ok = true;
   for(int p = 0; p < longueur && ok; p += 16000)
     {
      string morceau = StringSubstr(contenu,p,16000);
      ok = FileWriteString(h,morceau) >= (uint)StringLen(morceau);
     }
   int erreur = GetLastError();
   FileClose(h);
   if(!ok)
     {
      PrintFormat("ScalpIA mesure | ERREUR : ecriture incomplete de MQL5\\Files\\%s (erreur %d)",provisoire,erreur);
      return(false);
     }
   ResetLastError();
   if(!FileMove(provisoire,0,nom,FILE_REWRITE))
     {
      PrintFormat("ScalpIA mesure | ERREUR : le fichier MQL5\\Files\\%s n'a pas pu etre renomme en %s (erreur %d)",provisoire,nom,GetLastError());
      return(false);
     }
   return(true);
  }

//+------------------------------------------------------------------+
void OnStart()
  {
   g_debutMs = GetTickCount64();
   bool connecte = TerminalInfoInteger(TERMINAL_CONNECTED) != 0;
   if(!connecte)
      Print("ScalpIA mesure | ATTENTION : le terminal n'est pas connecte ; connectez-vous au compte demo puis relancez.");

   CJson j;
   j.Texte("format","ScalpIA_mesure_compte");
   j.Entier("version",VERSION_FORMAT);
   j.Texte("a_savoir","aucun numero de compte, aucun nom ; null = valeur que MT5 n'a pas donnee ; jours : 0 = dimanche, 6 = samedi ; heures du serveur sauf mention UTC");
   j.Objet("parametres");
   j.Texte("indices",InpIndices);
   j.Entier("jours",InpJours);
   j.Entier("minutes_max",InpMinutesMax);
   j.Entier("mois_sonde",InpMoisSonde);
   j.FinObjet();
   EcrireCompte(j,connecte);
   EcrireTerminal(j,connecte);
   ChoisirRegle(j,connecte);

   string demandes[];
   int nb = StringSplit(InpIndices,',',demandes);
   int trouves = 0, faits = 0;
   AFinir reste[];
   if(nb <= 0 || ArrayResize(reste,nb) != nb)
     {
      Print("ScalpIA mesure | ERREUR : liste des indices vide ou memoire insuffisante");
      Alert("ScalpIA : la mesure a echoue (liste des indices vide ?). Voir l'onglet Experts.");
      return;
     }
   for(int i = 0; i < nb; i++)
     {
      reste[i].sym = "";
      reste[i].ajoute = false;
      reste[i].premierLu = 0;
      reste[i].erreurs = "";
     }
   bool mesure[];
   ArrayResize(mesure,nb);
   ArrayInitialize(mesure,false);
   j.Objet("indices");
   for(int i = 0; i < nb && !IsStopped(); i++)
     {
      StringTrimLeft(demandes[i]);
      StringTrimRight(demandes[i]);
      if(StringLen(demandes[i]) == 0)
         continue;
      Comment(StringFormat("ScalpIA : mesure de l'indice %d sur %d (%s)...",i + 1,nb,demandes[i]));
      if(MesurerIndice(j,demandes[i],i,nb,reste[i]))
         trouves++;
      mesure[i] = true;
      faits++;
     }
   j.FinObjet();
   bool complet = !IsStopped();                       // tous les indices ont ete mesures
   j.Entier("indices_mesures",faits);
   j.Entier("indices_trouves",trouves);
   j.Brut("duree_s","@DUREE@");
   j.Logique("complet",complet);
   string texte = j.Fermer();
   for(int i = 0; i < nb; i++)
      if(mesure[i])
        {
         Comment(StringFormat("ScalpIA : recherche du plus ancien tick, %d sur %d (%s)...",i + 1,nb,demandes[i]));
         FinirIndice(texte,reste[i],i,nb);
        }
   StringReplace(texte,"@DUREE@",TexteNombre((double)TempsEcoule() / 1000.0));
   Comment("");

   if(!EcrireFichier(InpFichier,texte))
     {
      Alert("ScalpIA : la mesure a echoue, le fichier n'a pas pu etre ecrit. Voir l'onglet Experts.");
      return;
     }
   PrintFormat("ScalpIA mesure | FINI en %.0f s : %d indices trouves sur %d. Fichier : MQL5\\Files\\%s (menu Fichier > Ouvrir le dossier des donnees)",
               (double)TempsEcoule() / 1000.0,trouves,faits,InpFichier);
   if(complet)
      Alert("ScalpIA : mesure finie (" + IntegerToString(trouves) + " indices sur " + IntegerToString(faits) +
            "). Fichier : MQL5\\Files\\" + InpFichier + " (menu Fichier > Ouvrir le dossier des donnees)");
  }
//+------------------------------------------------------------------+
