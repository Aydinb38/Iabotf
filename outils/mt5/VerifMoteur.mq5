//+------------------------------------------------------------------+
//|                                                  VerifMoteur.mq5 |
//|  ScalpIA - verification du moteur de simulation exact au tick    |
//|                                                                  |
//|  But : rejouer, dans le testeur de MetaTrader 5 (mode "calculs   |
//|  mathematiques", Model=3, le seul qui demarre sans compte), les  |
//|  memes ordres que le moteur Python labo/moteur_ticks.py, avec les|
//|  memes regles, et ecrire un resultat par ordre pour que          |
//|  outils/verif_mt5.py compare les deux, ordre par ordre.          |
//|                                                                  |
//|  ATTENTION : ce n'est PAS la simulation d'ordres officielle de   |
//|  MT5. Dans ce mode le testeur ne donne ni ticks ni ordres : c'est|
//|  ce programme qui lit les ticks et applique les regles suivantes.|
//|  Les regles sont ecrites ici une seconde fois, d'une autre facon |
//|  que dans le moteur Python : le moteur Python prend chaque ordre |
//|  et cherche ses ticks ; ce programme lit les ticks un par un,    |
//|  dans l'ordre, comme un EA qui recoit OnTick, et fait avancer    |
//|  chaque ordre d'une etape a la suivante.                         |
//|                                                                  |
//|  Fichiers (dans Common\Files, ecrits par outils/verif_mt5.py) :  |
//|   ticks  : 24 octets par tick = temps en millisecondes (entier   |
//|            64 bits), prix milieu (double), demi-spread (double) ;|
//|            dans l'ordre du temps. bid = milieu - demi,           |
//|            ask = milieu + demi.                                  |
//|   ordres : 48 octets par ordre = minute de decision (secondes),  |
//|            sens (+1 achat, -1 vente), distance de l'objectif,    |
//|            distance du stop (doubles, en points), duree maximale |
//|            (secondes, 0 = aucune), instant limite (secondes).    |
//|   sortie : CSV (separateur ;), une ligne par ordre, dans l'ordre |
//|            du fichier d'ordres : numero, etat, motif (pourquoi un|
//|            ordre n'est pas execute : 1 minute sans tick,         |
//|            2 distance trop petite, 3 niveau deja atteint), heure |
//|            d'entree (ms), prix d'entree, heure de sortie (ms),   |
//|            prix de sortie, prix de reference, puis les 64 bits de|
//|            ces trois prix en hexadecimal. Derniere ligne "FIN" : |
//|            nombres d'ordres et de ticks, latence, distance       |
//|            minimale, total, marge EPS et borne de l'instant      |
//|            limite, pour prouver que le fichier est complet et que|
//|            les bons parametres et les bonnes constantes ont      |
//|            servi.                                                |
//|                                                                  |
//|  Regles (chaque ordre est seul au monde, sans lien avec les      |
//|  autres) :                                                       |
//|   1. DECISION. L'ordre est decide au premier tick dont l'heure   |
//|      est >= debut de sa minute, si ce tick arrive moins de 60    |
//|      secondes apres ce debut. Sinon il n'y a pas d'ordre.        |
//|   2. PRIX DE REFERENCE = cotation du tick de decision : ask pour |
//|      un achat, bid pour une vente. L'objectif et le stop sont a  |
//|      une distance donnee de ce prix. Si une des deux distances   |
//|      est plus petite que la distance minimale, l'ordre n'est pas |
//|      envoye.                                                     |
//|   3. EXECUTION. L'ordre arrive "latence" millisecondes apres le  |
//|      tick de decision. Il est execute a la cotation en vigueur a |
//|      cet instant : le dernier tick dont l'heure est <= heure du  |
//|      tick de decision + latence (a heure egale, le dernier du    |
//|      fichier). Achat a l'ask, vente au bid. L'heure d'entree     |
//|      notee est : heure du tick de decision + latence.            |
//|   4. REFUS. Si, a cette cotation, le prix de fermeture (bid pour |
//|      un achat, ask pour une vente) est deja au niveau de         |
//|      l'objectif ou du stop (a la distance minimale pres, plus la |
//|      marge EPS de la regle 8), l'ordre n'est pas execute.        |
//|   5. STOP ET OBJECTIF, a chaque tick qui suit la cotation        |
//|      d'execution. D'abord le stop : il se declenche au premier   |
//|      tick ou le prix de fermeture est au niveau du stop ou       |
//|      au-dela, et la position est fermee AU PRIX DE CE TICK.      |
//|      Sinon l'objectif : seulement si le prix de fermeture l'a    |
//|      STRICTEMENT depasse, et la position est fermee au prix de   |
//|      l'objectif.                                                 |
//|   6. ECHEANCE = le plus tot de (debut de la minute + duree       |
//|      maximale) et de l'instant limite ; a egalite c'est l'instant|
//|      limite qui compte. L'instant limite est borne a             |
//|      2305843009213693 secondes, pour ne pas deborder une fois    |
//|      compte en millisecondes. Au premier tick dont l'heure est   |
//|      >= echeance, la sortie est decidee ; l'ordre de sortie      |
//|      arrive "latence" millisecondes plus tard. Entre-temps le    |
//|      stop et l'objectif restent actifs a chaque tick (y compris  |
//|      le tick de la decision). Si aucun ne se declenche, la       |
//|      position est fermee a la cotation en vigueur a l'arrivee de |
//|      l'ordre ; heure de sortie notee : heure du tick de decision |
//|      + latence.                                                  |
//|   7. FIN DES DONNEES. Une position encore ouverte au dernier tick|
//|      est fermee a la cotation de ce tick (etat 6), a l'heure de  |
//|      ce tick, ou a l'heure d'entree si elle est plus tardive (un |
//|      ordre d'entree encore en route est execute a la cotation du |
//|      dernier tick : la sortie n'est jamais datee avant l'entree).|
//|      Un ordre de sortie encore en route est execute a la cotation|
//|      du dernier tick, a son heure d'arrivee.                     |
//|   8. TOUCHE EXACTE. Marge EPS = 1e-9 point, du cote prudent : un |
//|      stop touche a EPS pres est declenche ; un objectif n'est    |
//|      execute que s'il est depasse de plus de EPS ; le refus de la|
//|      regle 4 est elargi de EPS. Les arrondis des nombres a       |
//|      virgule ne decident donc jamais d'un trade.                 |
//|                                                                  |
//|  Etats ecrits (les memes codes que le moteur Python) :           |
//|   0 non execute, 1 objectif, 2 stop, 4 duree maximale,           |
//|   5 instant limite, 6 fin des donnees.                           |
//+------------------------------------------------------------------+
#property copyright "ScalpIA - verification du moteur"
#property version   "1.10"
#property description "Rejoue des ordres independants sur un fichier de ticks avec les regles de labo/moteur_ticks.py."
#property description "Mode calculs mathematiques du testeur (Model=3), hors ligne, sans compte."

input string InpFichierTicks  = "scalpia\\verif_mt5.ticks";          // Ticks binaires dans Common\Files
input string InpFichierOrdres = "scalpia\\verif_mt5.ordres";         // Ordres binaires dans Common\Files
input string InpFichierSortie = "scalpia\\verif_mt5_resultats.csv";  // Resultats (CSV) dans Common\Files
input int    InpLatenceMs     = 250;                                 // Delai d'execution en millisecondes
input double InpDistMin       = 0.0;                                 // Distance minimale objectif/stop (points)

#define TICKS_PAR_BLOC    1000000     // ticks lus d'un coup
#define OCTETS_PAR_TICK   24
#define OCTETS_PAR_ORDRE  48
#define MS_PAR_MINUTE     60000
#define EPS               1e-9                 // marge des touches exactes (regle 8), la meme que labo/moteur_ticks.py
#define SANS_LIMITE       2305843009213693     // plus grand instant limite (secondes) qui tient en millisecondes

//--- etat final d'un ordre (codes du moteur Python)
#define ETAT_NON_EXECUTE  0
#define ETAT_OBJECTIF     1
#define ETAT_STOP         2
#define ETAT_TEMPS        4
#define ETAT_LIMITE       5
#define ETAT_FIN_DONNEES  6

//--- pourquoi un ordre n'a pas ete execute (colonne d'explication, absente du moteur Python)
#define MOTIF_AUCUN       0     // l'ordre a ete execute
#define MOTIF_SANS_TICK   1     // aucun tick dans la minute de decision
#define MOTIF_DISTANCE    2     // objectif ou stop plus pres que la distance minimale
#define MOTIF_NIVEAU      3     // objectif ou stop deja atteint au moment de l'execution

//--- ou en est un ordre pendant le rejeu
enum ENUM_PHASE
  {
   PHASE_ATTEND_SA_MINUTE,      // sa minute n'a pas encore commence
   PHASE_ENTREE_EN_ROUTE,       // decide, l'ordre d'entree n'est pas encore arrive
   PHASE_POSITION_OUVERTE,      // execute, stop et objectif surveilles
   PHASE_SORTIE_EN_ROUTE,       // echeance passee, l'ordre de sortie n'est pas encore arrive
   PHASE_TERMINE
  };

struct Tick
  {
   long   ms;        // millisecondes depuis 1970
   double milieu;    // (bid + ask) / 2
   double demi;      // demi-spread
  };

struct Ordre
  {
   long   minute;    // debut de la minute de decision, secondes depuis 1970
   long   sens;      // +1 achat, -1 vente
   double objectif;  // distance de l'objectif, en points
   double stop;      // distance du stop, en points
   long   dureeMax;  // duree maximale en secondes, 0 = aucune
   long   limite;    // instant limite, secondes depuis 1970
  };

struct Suivi
  {
   ENUM_PHASE phase;
   int        etat;          // etat final
   int        motif;         // explication quand etat = 0
   double     prixRef;       // cotation du tick de decision
   double     nivObjectif;   // prix de l'objectif
   double     nivStop;       // prix du stop
   long       echeance;      // heure (ms) a partir de laquelle la sortie au temps est decidee
   int        etatEcheance;  // ETAT_TEMPS ou ETAT_LIMITE
   long       arrivee;       // heure (ms) ou l'ordre en route (entree ou sortie) arrive
   long       msEntree;
   double     prixEntree;
   long       msSortie;
   double     prixSortie;
  };

union BitsDouble
  {
   double valeur;
   ulong  bits;
  };

Ordre  g_ordres[];
Suivi  g_suivi[];
int    g_nbOrdres   = 0;
int    g_parMinute[];           // numeros des ordres, ranges par minute de decision croissante
int    g_prochain   = 0;        // premier ordre de g_parMinute dont la minute n'a pas commence
int    g_actifs[];              // ordres en route ou positions ouvertes
int    g_nbActifs   = 0;
int    g_maxActifs  = 0;        // plus grand nombre d'ordres suivis en meme temps

//--- la cotation en vigueur juste avant le tick en cours : c'est elle qui sert quand un ordre
//--- arrive entre deux ticks
long   g_msAvant    = 0;
double g_bidAvant   = 0.0;
double g_askAvant   = 0.0;
long   g_nbTicks    = 0;

//+------------------------------------------------------------------+
ulong Bits(const double x)
  {
   BitsDouble b;
   b.valeur = x;
   return(b.bits);
  }

//+------------------------------------------------------------------+
//| Retire de la liste des ordres suivis celui qui est a la place a  |
//+------------------------------------------------------------------+
void Oublier(const int a)
  {
   g_nbActifs--;
   g_actifs[a] = g_actifs[g_nbActifs];
  }

//+------------------------------------------------------------------+
//| Regles 1 et 2 : le tick en cours est le premier depuis le debut  |
//| de la minute de l'ordre k                                        |
//+------------------------------------------------------------------+
void Decider(const int k,const long ms,const double bid,const double ask)
  {
   long debut = g_ordres[k].minute * 1000;
   g_suivi[k].phase = PHASE_TERMINE;
   if(ms >= debut + MS_PAR_MINUTE)
     {
      g_suivi[k].motif = MOTIF_SANS_TICK;      // la minute est passee sans tick : pas de bougie, pas de decision
      return;
     }
   if(g_ordres[k].objectif < InpDistMin || g_ordres[k].stop < InpDistMin)
     {
      g_suivi[k].motif = MOTIF_DISTANCE;
      return;
     }
   if(g_ordres[k].sens > 0)
     {
      g_suivi[k].prixRef     = ask;
      g_suivi[k].nivObjectif = ask + g_ordres[k].objectif;
      g_suivi[k].nivStop     = ask - g_ordres[k].stop;
     }
   else
     {
      g_suivi[k].prixRef     = bid;
      g_suivi[k].nivObjectif = bid - g_ordres[k].objectif;
      g_suivi[k].nivStop     = bid + g_ordres[k].stop;
     }
   //--- regle 6 : l'echeance est connue des la decision
   long limite = g_ordres[k].limite;
   if(limite > SANS_LIMITE)
      limite = SANS_LIMITE;                   // "pas d'instant limite" : ne deborde pas une fois en millisecondes
   g_suivi[k].echeance     = limite * 1000;
   g_suivi[k].etatEcheance = ETAT_LIMITE;
   if(g_ordres[k].dureeMax > 0 && debut + g_ordres[k].dureeMax * 1000 < g_suivi[k].echeance)
     {
      g_suivi[k].echeance     = debut + g_ordres[k].dureeMax * 1000;
      g_suivi[k].etatEcheance = ETAT_TEMPS;
     }
   //--- regle 3 : l'ordre part, il arrivera apres la latence
   g_suivi[k].arrivee = ms + InpLatenceMs;
   g_suivi[k].phase   = PHASE_ENTREE_EN_ROUTE;
   g_actifs[g_nbActifs] = k;
   g_nbActifs++;
   if(g_nbActifs > g_maxActifs)
      g_maxActifs = g_nbActifs;
  }

//+------------------------------------------------------------------+
//| Regles 3 et 4 : l'ordre d'entree de l'ordre k est execute a la   |
//| cotation (bid, ask). Rend false s'il est refuse.                 |
//+------------------------------------------------------------------+
bool ExecuterEntree(const int k,const double bid,const double ask)
  {
   bool refuse;
   // Les comparaisons sont ecrites sous la meme forme que dans le moteur Python
   // (niveau - distance minimale - marge, niveau + distance minimale + marge) pour que
   // les arrondis des nombres a virgule soient exactement les memes.
   if(g_ordres[k].sens > 0)
      refuse = (bid >= g_suivi[k].nivObjectif - InpDistMin - EPS || bid <= g_suivi[k].nivStop + InpDistMin + EPS);
   else
      refuse = (ask <= g_suivi[k].nivObjectif + InpDistMin + EPS || ask >= g_suivi[k].nivStop - InpDistMin - EPS);
   if(refuse)
     {
      g_suivi[k].phase = PHASE_TERMINE;
      g_suivi[k].motif = MOTIF_NIVEAU;
      return(false);
     }
   g_suivi[k].prixEntree = (g_ordres[k].sens > 0 ? ask : bid);
   g_suivi[k].msEntree   = g_suivi[k].arrivee;
   g_suivi[k].phase      = PHASE_POSITION_OUVERTE;
   return(true);
  }

//+------------------------------------------------------------------+
//| Ferme la position de l'ordre k                                   |
//+------------------------------------------------------------------+
void Fermer(const int k,const int etat,const long ms,const double prix)
  {
   g_suivi[k].etat       = etat;
   g_suivi[k].msSortie   = ms;
   g_suivi[k].prixSortie = prix;
   g_suivi[k].phase      = PHASE_TERMINE;
  }

//+------------------------------------------------------------------+
//| Regles 5 et 8 : stop puis objectif de la position k sur le tick  |
//| en cours. Rend true si la position a ete fermee.                 |
//+------------------------------------------------------------------+
bool StopOuObjectif(const int k,const long ms,const double bid,const double ask)
  {
   if(g_ordres[k].sens > 0)
     {
      if(bid <= g_suivi[k].nivStop + EPS)     { Fermer(k,ETAT_STOP,ms,bid);                        return(true); }
      if(bid >  g_suivi[k].nivObjectif + EPS) { Fermer(k,ETAT_OBJECTIF,ms,g_suivi[k].nivObjectif); return(true); }
     }
   else
     {
      if(ask >= g_suivi[k].nivStop - EPS)     { Fermer(k,ETAT_STOP,ms,ask);                        return(true); }
      if(ask <  g_suivi[k].nivObjectif - EPS) { Fermer(k,ETAT_OBJECTIF,ms,g_suivi[k].nivObjectif); return(true); }
     }
   return(false);
  }

//+------------------------------------------------------------------+
//| Un nouveau tick arrive                                           |
//+------------------------------------------------------------------+
void TraiterTick(const long ms,const double bid,const double ask)
  {
   //--- 1) les ordres deja decides
   for(int a = g_nbActifs - 1; a >= 0; a--)
     {
      int  k = g_actifs[a];
      bool termine = false;
      if(g_suivi[k].phase == PHASE_ENTREE_EN_ROUTE)
        {
         if(ms <= g_suivi[k].arrivee)
            continue;                     // l'ordre n'est pas encore arrive : ce tick remplace seulement la cotation en vigueur
         // l'ordre est arrive avant ce tick : il a ete execute a la cotation precedente
         termine = !ExecuterEntree(k,g_bidAvant,g_askAvant);
        }
      if(!termine)
        {
         if(g_suivi[k].phase == PHASE_POSITION_OUVERTE)
           {
            if(ms >= g_suivi[k].echeance)
              {
               // regle 6 : la sortie est decidee sur ce tick, l'ordre de sortie part
               g_suivi[k].phase   = PHASE_SORTIE_EN_ROUTE;
               g_suivi[k].arrivee = ms + InpLatenceMs;
              }
            termine = StopOuObjectif(k,ms,bid,ask);
           }
         else   // PHASE_SORTIE_EN_ROUTE
           {
            if(ms > g_suivi[k].arrivee)
              {
               // l'ordre de sortie est arrive avant ce tick : execute a la cotation precedente
               Fermer(k,g_suivi[k].etatEcheance,g_suivi[k].arrivee,(g_ordres[k].sens > 0 ? g_bidAvant : g_askAvant));
               termine = true;
              }
            else
               termine = StopOuObjectif(k,ms,bid,ask);
           }
        }
      if(termine)
         Oublier(a);
     }

   //--- 2) les ordres dont la minute a commence : ce tick est leur tick de decision
   while(g_prochain < g_nbOrdres && g_ordres[g_parMinute[g_prochain]].minute * 1000 <= ms)
     {
      Decider(g_parMinute[g_prochain],ms,bid,ask);
      g_prochain++;
     }

   g_msAvant  = ms;
   g_bidAvant = bid;
   g_askAvant = ask;
   g_nbTicks++;
  }

//+------------------------------------------------------------------+
//| Regle 7 : il n'y a plus de tick                                  |
//+------------------------------------------------------------------+
void FinDesDonnees()
  {
   for(int a = g_nbActifs - 1; a >= 0; a--)
     {
      int k = g_actifs[a];
      // un ordre d'entree encore en route est execute a la derniere cotation connue
      if(g_suivi[k].phase == PHASE_ENTREE_EN_ROUTE && !ExecuterEntree(k,g_bidAvant,g_askAvant))
         continue;
      double fermeture = (g_ordres[k].sens > 0 ? g_bidAvant : g_askAvant);
      if(g_suivi[k].phase == PHASE_POSITION_OUVERTE)
        {
         // heure du dernier tick, ou heure d'entree si l'ordre d'entree est arrive apres lui :
         // la sortie n'est jamais datee avant l'entree
         long msFin = (g_msAvant > g_suivi[k].msEntree ? g_msAvant : g_suivi[k].msEntree);
         Fermer(k,ETAT_FIN_DONNEES,msFin,fermeture);
        }
      else   // un ordre de sortie encore en route est execute a la derniere cotation connue
         Fermer(k,g_suivi[k].etatEcheance,g_suivi[k].arrivee,fermeture);
     }
   g_nbActifs = 0;
   // les ordres dont la minute commence apres le dernier tick n'ont jamais eu de tick de decision
   for(int i = g_prochain; i < g_nbOrdres; i++)
     {
      g_suivi[g_parMinute[i]].phase = PHASE_TERMINE;
      g_suivi[g_parMinute[i]].motif = MOTIF_SANS_TICK;
     }
   g_prochain = g_nbOrdres;
  }

//+------------------------------------------------------------------+
//| Lit le fichier des ordres et les range par minute de decision    |
//+------------------------------------------------------------------+
bool LireOrdres()
  {
   ResetLastError();
   int h = FileOpen(InpFichierOrdres,FILE_READ|FILE_BIN|FILE_SHARE_READ|FILE_COMMON);
   if(h == INVALID_HANDLE)
     {
      PrintFormat("VERIF_ERREUR ouverture du fichier d'ordres impossible (%s), erreur %d",InpFichierOrdres,GetLastError());
      return(false);
     }
   ulong taille = FileSize(h);
   if(taille % (ulong)OCTETS_PAR_ORDRE != 0)
     {
      PrintFormat("VERIF_ERREUR taille du fichier d'ordres (%I64u octets) : pas un multiple de %d",taille,OCTETS_PAR_ORDRE);
      FileClose(h);
      return(false);
     }
   int attendus = (int)(taille / (ulong)OCTETS_PAR_ORDRE);
   int lus = 0;
   if(attendus > 0)
      lus = (int)FileReadArray(h,g_ordres);
   FileClose(h);
   if(lus != attendus)
     {
      PrintFormat("VERIF_ERREUR lecture des ordres incomplete : %d lus, %d attendus",lus,attendus);
      return(false);
     }
   g_nbOrdres = lus;
   ArrayResize(g_suivi,g_nbOrdres);
   ArrayResize(g_parMinute,g_nbOrdres);
   ArrayResize(g_actifs,g_nbOrdres);
   long cle[][2];                    // (minute, numero) : ArraySort range les lignes d'apres la premiere colonne
   ArrayResize(cle,g_nbOrdres);
   for(int k = 0; k < g_nbOrdres; k++)
     {
      if(g_ordres[k].sens != 1 && g_ordres[k].sens != -1)
        {
         PrintFormat("VERIF_ERREUR ordre %d : le sens doit valoir +1 ou -1 (lu %I64d)",k,g_ordres[k].sens);
         return(false);
        }
      g_suivi[k].phase        = PHASE_ATTEND_SA_MINUTE;
      g_suivi[k].etat         = ETAT_NON_EXECUTE;
      g_suivi[k].motif        = MOTIF_AUCUN;
      g_suivi[k].prixRef      = 0.0;
      g_suivi[k].nivObjectif  = 0.0;
      g_suivi[k].nivStop      = 0.0;
      g_suivi[k].echeance     = 0;
      g_suivi[k].etatEcheance = ETAT_LIMITE;
      g_suivi[k].arrivee      = 0;
      g_suivi[k].msEntree     = 0;
      g_suivi[k].prixEntree   = 0.0;
      g_suivi[k].msSortie     = 0;
      g_suivi[k].prixSortie   = 0.0;
      cle[k][0] = g_ordres[k].minute;
      cle[k][1] = k;
     }
   if(g_nbOrdres > 0 && !ArraySort(cle))
     {
      PrintFormat("VERIF_ERREUR tri des ordres impossible, erreur %d",GetLastError());
      return(false);
     }
   for(int i = 0; i < g_nbOrdres; i++)
     {
      g_parMinute[i] = (int)cle[i][1];
      if(i > 0 && cle[i][0] < cle[i-1][0])
        {
         PrintFormat("VERIF_ERREUR tri des ordres incorrect a la place %d",i);
         return(false);
        }
     }
   g_prochain  = 0;
   g_nbActifs  = 0;
   g_maxActifs = 0;
   return(true);
  }

//+------------------------------------------------------------------+
//| Lit les ticks bloc par bloc et les rejoue dans l'ordre           |
//+------------------------------------------------------------------+
bool RejouerTicks()
  {
   ResetLastError();
   int h = FileOpen(InpFichierTicks,FILE_READ|FILE_BIN|FILE_SHARE_READ|FILE_COMMON);
   if(h == INVALID_HANDLE)
     {
      PrintFormat("VERIF_ERREUR ouverture du fichier de ticks impossible (%s), erreur %d",InpFichierTicks,GetLastError());
      return(false);
     }
   ulong taille = FileSize(h);
   if(taille % (ulong)OCTETS_PAR_TICK != 0)
     {
      PrintFormat("VERIF_ERREUR taille du fichier de ticks (%I64u octets) : pas un multiple de %d",taille,OCTETS_PAR_TICK);
      FileClose(h);
      return(false);
     }
   long attendus = (long)(taille / (ulong)OCTETS_PAR_TICK);
   Tick bloc[];
   ArrayResize(bloc,TICKS_PAR_BLOC);
   g_nbTicks = 0;
   bool correct = true;
   while(correct && !IsStopped())
     {
      uint lus = FileReadArray(h,bloc,0,TICKS_PAR_BLOC);
      if(lus == 0)
         break;
      for(uint i = 0; i < lus; i++)
        {
         if(g_nbTicks > 0 && bloc[i].ms < g_msAvant)
           {
            PrintFormat("VERIF_ERREUR tick %I64d : le temps recule (%I64d apres %I64d)",g_nbTicks,bloc[i].ms,g_msAvant);
            correct = false;
            break;
           }
         TraiterTick(bloc[i].ms,bloc[i].milieu - bloc[i].demi,bloc[i].milieu + bloc[i].demi);
        }
     }
   FileClose(h);
   if(correct && IsStopped())
     {
      Print("VERIF_ERREUR rejeu interrompu par le testeur");
      correct = false;
     }
   if(correct && g_nbTicks != attendus)
     {
      PrintFormat("VERIF_ERREUR lecture des ticks incomplete : %I64d lus, %I64d attendus",g_nbTicks,attendus);
      correct = false;
     }
   return(correct);
  }

//+------------------------------------------------------------------+
//| Ecrit une ligne par ordre. Les prix sont ecrits deux fois : en   |
//| decimal avec 17 chiffres significatifs (assez pour retrouver le  |
//| nombre exact) et sous forme des 64 bits du nombre en hexadecimal.|
//| Un ordre non execute a tous ses champs a zero, comme dans le     |
//| moteur Python.                                                   |
//+------------------------------------------------------------------+
bool EcrireResultats(const double total)
  {
   ResetLastError();
   int h = FileOpen(InpFichierSortie,FILE_WRITE|FILE_TXT|FILE_ANSI|FILE_COMMON);
   if(h == INVALID_HANDLE)
     {
      PrintFormat("VERIF_ERREUR ecriture des resultats impossible (%s), erreur %d",InpFichierSortie,GetLastError());
      return(false);
     }
   FileWriteString(h,"ordre;etat;motif;t_entree_ms;prix_entree;t_sortie_ms;prix_sortie;prix_ref;bits_prix_entree;bits_prix_sortie;bits_prix_ref\r\n");
   for(int k = 0; k < g_nbOrdres; k++)
     {
      long   msEntree = 0,msSortie = 0;
      double prixEntree = 0.0,prixSortie = 0.0,prixRef = 0.0;
      if(g_suivi[k].etat != ETAT_NON_EXECUTE)
        {
         msEntree   = g_suivi[k].msEntree;
         prixEntree = g_suivi[k].prixEntree;
         msSortie   = g_suivi[k].msSortie;
         prixSortie = g_suivi[k].prixSortie;
         prixRef    = g_suivi[k].prixRef;
        }
      FileWriteString(h,StringFormat("%d;%d;%d;%I64d;%.17g;%I64d;%.17g;%.17g;%016I64X;%016I64X;%016I64X\r\n",
                                     k,g_suivi[k].etat,g_suivi[k].motif,msEntree,prixEntree,msSortie,prixSortie,prixRef,
                                     Bits(prixEntree),Bits(prixSortie),Bits(prixRef)));
     }
   // derniere ligne : preuve que le fichier est complet
   double marge  = EPS;
   long   borne  = SANS_LIMITE;
   FileWriteString(h,StringFormat("FIN;%d;%I64d;%d;%.17g;%016I64X;%.17g;%016I64X;%.17g;%016I64X;%I64d\r\n",
                                  g_nbOrdres,g_nbTicks,InpLatenceMs,InpDistMin,Bits(InpDistMin),total,Bits(total),
                                  marge,Bits(marge),borne));
   FileClose(h);
   return(true);
  }

//+------------------------------------------------------------------+
int OnInit()
  {
   if(sizeof(Tick) != OCTETS_PAR_TICK || sizeof(Ordre) != OCTETS_PAR_ORDRE)
     {
      PrintFormat("VERIF_ERREUR tailles inattendues : tick %d octets, ordre %d octets",sizeof(Tick),sizeof(Ordre));
      return(INIT_FAILED);
     }
   if(InpLatenceMs < 0)
     {
      Print("VERIF_ERREUR la latence doit etre positive ou nulle");
      return(INIT_PARAMETERS_INCORRECT);
     }
   if(!FileIsExist(InpFichierTicks,FILE_COMMON))
     {
      PrintFormat("VERIF_ERREUR fichier de ticks absent de Common\\Files : %s",InpFichierTicks);
      return(INIT_FAILED);
     }
   if(!FileIsExist(InpFichierOrdres,FILE_COMMON))
     {
      PrintFormat("VERIF_ERREUR fichier d'ordres absent de Common\\Files : %s",InpFichierOrdres);
      return(INIT_FAILED);
     }
   return(INIT_SUCCEEDED);
  }

//+------------------------------------------------------------------+
//| En mode calculs mathematiques le testeur appelle OnInit puis     |
//| OnTester : tout le rejeu se fait ici. La valeur rendue est le    |
//| total, en points, des gains et pertes des ordres executes        |
//| (prix de sortie - prix d'entree pour un achat, l'inverse pour    |
//| une vente), additionnes dans l'ordre du fichier.                 |
//+------------------------------------------------------------------+
double OnTester()
  {
   ulong t0 = GetMicrosecondCount();
   if(!LireOrdres())
      return(0.0);
   if(!RejouerTicks())
      return(0.0);
   FinDesDonnees();

   double total = 0.0;
   int nbEtat[7];
   int nbMotif[4];
   ArrayInitialize(nbEtat,0);
   ArrayInitialize(nbMotif,0);
   for(int k = 0; k < g_nbOrdres; k++)
     {
      nbEtat[g_suivi[k].etat]++;
      if(g_suivi[k].etat == ETAT_NON_EXECUTE)
         nbMotif[g_suivi[k].motif]++;
      else
         total += (double)g_ordres[k].sens * (g_suivi[k].prixSortie - g_suivi[k].prixEntree);
     }
   if(!EcrireResultats(total))
      return(0.0);

   double secondes = (double)(GetMicrosecondCount() - t0) / 1000000.0;
   PrintFormat("VERIF ticks=%I64d ordres=%d executes=%d non_executes=%d sans_tick=%d distance=%d niveau_atteint=%d objectif=%d stop=%d temps=%d limite=%d fin_donnees=%d suivis_max=%d latence_ms=%d dist_min=%.17g total=%.17g duree_s=%.3f",
               g_nbTicks,g_nbOrdres,g_nbOrdres - nbEtat[ETAT_NON_EXECUTE],nbEtat[ETAT_NON_EXECUTE],
               nbMotif[MOTIF_SANS_TICK],nbMotif[MOTIF_DISTANCE],nbMotif[MOTIF_NIVEAU],
               nbEtat[ETAT_OBJECTIF],nbEtat[ETAT_STOP],nbEtat[ETAT_TEMPS],nbEtat[ETAT_LIMITE],nbEtat[ETAT_FIN_DONNEES],
               g_maxActifs,InpLatenceMs,InpDistMin,total,secondes);
   return(total);
  }
//+------------------------------------------------------------------+
