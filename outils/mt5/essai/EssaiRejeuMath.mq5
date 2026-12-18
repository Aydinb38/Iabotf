//+------------------------------------------------------------------+
//|                                               EssaiRejeuMath.mq5 |
//|  EA d'essai pour le mode "calculs mathematiques" du testeur MT5   |
//|  (Model=3), le seul mode du testeur qui demarre SANS compte.      |
//|                                                                   |
//|  ATTENTION : dans ce mode le testeur ne fournit ni ticks, ni      |
//|  barres, ni indicateurs, ni ordres. Cet EA fait donc tout lui-    |
//|  meme : il relit les ticks dans un fichier binaire (ecrit par     |
//|  ImporterTicks avec l'option --binaire), reconstruit les barres   |
//|  M1 et simule les ordres avec des regles SIMPLES decrites plus    |
//|  bas. Ce n'est PAS la simulation d'ordres officielle de MT5.      |
//|                                                                   |
//|  Meme logique que EssaiMinimal.mq5 : croisement de deux moyennes  |
//|  simples des clotures M1 (prix bid), une seule position a la fois,|
//|  stop et objectif fixes en points.                                |
//|                                                                   |
//|  Regles d'execution simulees (les notres, pas celles de MT5) :    |
//|   - achat au prix ask, vente au prix bid du tick qui ouvre la     |
//|     nouvelle barre M1 (aucun delai, aucun glissement) ;           |
//|   - position acheteuse : stop touche quand bid <= stop, sortie    |
//|     au bid du tick ; objectif touche quand bid >= objectif,       |
//|     sortie au prix de l'objectif ;                                |
//|   - position vendeuse : pareil avec le prix ask ;                 |
//|   - si le stop et l'objectif sont touches par le meme tick, c'est |
//|     le stop qui compte ;                                          |
//|   - commission fixe par lot et par cote, pas de swap ;            |
//|   - la position encore ouverte au dernier tick est fermee.        |
//+------------------------------------------------------------------+
#property copyright "ScalpIA - essai de chaine"
#property version   "1.00"
#property description "Rejeu de ticks en mode calculs mathematiques (simulation d'ordres maison, hors ligne, sans compte)."

input string InpFichierTicks    = "scalpia\\ESSAI_SC.ticks";   // Ticks binaires dans Common\Files
input int    InpPeriodeRapide   = 10;        // Moyenne rapide (barres M1)
input int    InpPeriodeLente    = 30;        // Moyenne lente (barres M1)
input double InpLots            = 0.10;      // Volume par ordre (lots)
input int    InpStopPoints      = 3000;      // Stop en points
input int    InpTakePoints      = 3000;      // Objectif en points
input double InpPoint           = 0.01;      // Taille du point du symbole
input double InpTailleContrat   = 1.0;       // Taille du contrat (unites par lot)
input double InpCommissionLot   = 0.0;       // Commission par lot et par cote (devise du compte)
input double InpDepot           = 2000.0;    // Capital de depart
input string InpFichierTrades   = "scalpia\\rejeu_trades.csv"; // Liste des trades dans Common\Files (vide = rien)

#define TAILLE_BLOC 1000000     // ticks lus par bloc

struct TickSimple
  {
   long   ms;     // temps en millisecondes depuis 1970
   double bid;
   double ask;
  };

//--- etat de la position simulee
int    g_sens       = 0;       // 0 = pas de position, +1 = achat, -1 = vente
double g_prixEntree = 0.0;
double g_stop       = 0.0;
double g_objectif   = 0.0;
long   g_msEntree   = 0;

//--- comptes
double g_solde      = 0.0;
double g_soldeMax   = 0.0;
double g_reculMax   = 0.0;     // plus forte baisse du solde depuis un sommet
int    g_nbTrades   = 0;
int    g_nbGagnants = 0;
double g_gains      = 0.0;
double g_pertes     = 0.0;
long   g_nbTicks    = 0;
long   g_nbBarres   = 0;
int    g_hTrades    = INVALID_HANDLE;

//--- clotures M1 des dernieres barres terminees (tampon circulaire)
double g_clotures[];
int    g_taille     = 0;       // taille du tampon = InpPeriodeLente+1
int    g_nbClotures = 0;       // nombre de clotures deja rangees
int    g_pos        = 0;       // prochaine case a ecrire
long   g_minute     = -1;      // minute de la barre en cours
double g_dernierBid = 0.0;     // dernier bid de la barre en cours (= sa cloture a la fin)

//+------------------------------------------------------------------+
string Horodatage(const long ms)
  {
   return(TimeToString((datetime)(ms/1000),TIME_DATE|TIME_SECONDS)+StringFormat(".%03d",(int)(ms%1000)));
  }

//+------------------------------------------------------------------+
//| Moyenne simple des "periode" clotures, en remontant de "recul"   |
//| barres (0 = la derniere barre terminee)                           |
//+------------------------------------------------------------------+
double Moyenne(const int periode,const int recul)
  {
   double somme=0.0;
   for(int k=0; k<periode; k++)
     {
      int i=g_pos-1-recul-k;
      while(i<0) i+=g_taille;
      somme+=g_clotures[i];
     }
   return(somme/periode);
  }

//+------------------------------------------------------------------+
//| Ferme la position simulee et note le trade                        |
//+------------------------------------------------------------------+
void Fermer(const long ms,const double prix,const string raison)
  {
   double brut=(g_sens>0 ? prix-g_prixEntree : g_prixEntree-prix)*InpLots*InpTailleContrat;
   double commission=2.0*InpCommissionLot*InpLots;
   double net=brut-commission;
   g_solde+=net;
   g_nbTrades++;
   if(net>0.0) { g_nbGagnants++; g_gains+=net; }
   else        g_pertes+=net;
   if(g_solde>g_soldeMax) g_soldeMax=g_solde;
   if(g_soldeMax-g_solde>g_reculMax) g_reculMax=g_soldeMax-g_solde;
   if(g_hTrades!=INVALID_HANDLE)
      FileWrite(g_hTrades,g_nbTrades,(g_sens>0 ? "achat" : "vente"),
                g_msEntree,Horodatage(g_msEntree),DoubleToString(g_prixEntree,5),
                ms,Horodatage(ms),DoubleToString(prix,5),raison,
                DoubleToString(InpLots,2),DoubleToString(brut,2),DoubleToString(commission,2),
                DoubleToString(net,2),DoubleToString(g_solde,2));
   g_sens=0;
  }

//+------------------------------------------------------------------+
//| Traite un tick : stop/objectif, puis decision a chaque barre      |
//+------------------------------------------------------------------+
void TraiterTick(const long ms,const double bid,const double ask)
  {
   g_nbTicks++;
   //--- 1) stop et objectif de la position en cours
   if(g_sens>0)
     {
      if(bid<=g_stop)          Fermer(ms,bid,"stop");
      else if(bid>=g_objectif) Fermer(ms,g_objectif,"objectif");
     }
   else if(g_sens<0)
     {
      if(ask>=g_stop)          Fermer(ms,ask,"stop");
      else if(ask<=g_objectif) Fermer(ms,g_objectif,"objectif");
     }

   //--- 2) nouvelle barre M1 ?
   long minute=ms/60000;
   if(minute==g_minute)
     {
      g_dernierBid=bid;
      return;
     }
   if(g_minute>=0)
     {
      // la barre precedente est terminee : on range sa cloture
      g_clotures[g_pos]=g_dernierBid;
      g_pos=(g_pos+1)%g_taille;
      if(g_nbClotures<g_taille) g_nbClotures++;
      g_nbBarres++;
     }
   g_minute=minute;
   g_dernierBid=bid;

   //--- 3) decision : croisement sur les deux dernieres barres terminees
   if(g_nbClotures<g_taille || g_sens!=0) return;
   double rapide0=Moyenne(InpPeriodeRapide,0),rapide1=Moyenne(InpPeriodeRapide,1);
   double lente0 =Moyenne(InpPeriodeLente,0), lente1 =Moyenne(InpPeriodeLente,1);
   if(rapide1<=lente1 && rapide0>lente0)
     {
      g_sens=1; g_prixEntree=ask; g_msEntree=ms;
      g_stop=ask-InpStopPoints*InpPoint;
      g_objectif=ask+InpTakePoints*InpPoint;
     }
   else if(rapide1>=lente1 && rapide0<lente0)
     {
      g_sens=-1; g_prixEntree=bid; g_msEntree=ms;
      g_stop=bid+InpStopPoints*InpPoint;
      g_objectif=bid-InpTakePoints*InpPoint;
     }
  }

//+------------------------------------------------------------------+
int OnInit()
  {
   if(InpPeriodeRapide<=0 || InpPeriodeLente<=InpPeriodeRapide || InpLots<=0.0 || InpPoint<=0.0)
     {
      Print("Parametres invalides : il faut 0 < rapide < lente, lots > 0, point > 0");
      return(INIT_PARAMETERS_INCORRECT);
     }
   if(!FileIsExist(InpFichierTicks,FILE_COMMON))
     {
      Print("Fichier de ticks absent de Common\\Files : ",InpFichierTicks);
      return(INIT_FAILED);
     }
   return(INIT_SUCCEEDED);
  }

//+------------------------------------------------------------------+
//| En mode calculs mathematiques, le testeur appelle OnInit puis     |
//| OnTester : tout le rejeu se fait ici. La valeur rendue est le     |
//| "resultat OnTester" du rapport (critere d'optimisation "Custom"). |
//+------------------------------------------------------------------+
double OnTester()
  {
   ulong t0=GetMicrosecondCount();
   g_solde=InpDepot; g_soldeMax=InpDepot; g_reculMax=0.0;
   g_taille=InpPeriodeLente+1;
   ArrayResize(g_clotures,g_taille);
   ArrayInitialize(g_clotures,0.0);

   ResetLastError();
   int h=FileOpen(InpFichierTicks,FILE_READ|FILE_BIN|FILE_SHARE_READ|FILE_COMMON);
   if(h==INVALID_HANDLE)
     {
      Print("Ouverture du fichier de ticks impossible, erreur ",GetLastError());
      return(0.0);
     }
   // la liste des trades n'est ecrite que pour un test simple (pas pendant une optimisation,
   // ou plusieurs agents ecriraient le meme fichier en meme temps)
   if(InpFichierTrades!="" && !MQLInfoInteger(MQL_OPTIMIZATION))
     {
      g_hTrades=FileOpen(InpFichierTrades,FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_COMMON,';');
      if(g_hTrades!=INVALID_HANDLE)
         FileWrite(g_hTrades,"numero","sens","entree_ms","entree","prix_entree",
                   "sortie_ms","sortie","prix_sortie","raison","lots","brut","commission","net","solde");
      else
         Print("Liste des trades non ecrite, erreur ",GetLastError());
     }

   TickSimple bloc[];
   ArrayResize(bloc,TAILLE_BLOC);
   long dernierMs=0; double dernierBid=0.0,dernierAsk=0.0;
   while(!IsStopped())
     {
      uint n=FileReadArray(h,bloc,0,TAILLE_BLOC);
      if(n==0) break;
      for(uint i=0; i<n; i++)
         TraiterTick(bloc[i].ms,bloc[i].bid,bloc[i].ask);
      dernierMs=bloc[n-1].ms; dernierBid=bloc[n-1].bid; dernierAsk=bloc[n-1].ask;
     }
   FileClose(h);
   if(g_sens!=0 && dernierMs>0)
      Fermer(dernierMs,(g_sens>0 ? dernierBid : dernierAsk),"fin");
   if(g_hTrades!=INVALID_HANDLE) { FileClose(g_hTrades); g_hTrades=INVALID_HANDLE; }

   double secondes=(double)(GetMicrosecondCount()-t0)/1000000.0;
   double net=g_solde-InpDepot;
   PrintFormat("REJEU ticks=%I64d barres_M1=%I64d trades=%d gagnants=%d net=%.2f gains=%.2f pertes=%.2f recul_max=%.2f solde=%.2f duree_s=%.3f",
               g_nbTicks,g_nbBarres,g_nbTrades,g_nbGagnants,net,g_gains,g_pertes,g_reculMax,g_solde,secondes);
   return(net);
  }
//+------------------------------------------------------------------+
