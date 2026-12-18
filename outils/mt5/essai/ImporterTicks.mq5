//+------------------------------------------------------------------+
//|                                                ImporterTicks.mq5 |
//|  Script : cree (ou met a jour) un SYMBOLE PERSONNALISE et y       |
//|  importe des ticks lus dans un fichier CSV place dans MQL5\Files. |
//|  Tout se passe hors ligne : aucun serveur, aucun compte.          |
//|                                                                   |
//|  Format du CSV (une ligne par tick, ordre chronologique) :        |
//|      temps_ms,bid,ask                                             |
//|  temps_ms = millisecondes depuis le 01/01/1970 (heure du fichier),|
//|  bid et ask = prix avec un point decimal. Les lignes qui ne       |
//|  commencent pas par un chiffre (en-tete) sont ignorees.           |
//|                                                                   |
//|  Lancement sans interface : voir outils/mt5/tester.sh (section    |
//|  [StartUp] Script=... ScriptParameters=... ShutdownTerminal=1).   |
//+------------------------------------------------------------------+
#property copyright "ScalpIA"
#property version   "1.00"
#property description "Import de ticks CSV vers un symbole personnalise (hors ligne)."

input string InpFichier        = "scalpia\\ticks.csv";  // CSV dans MQL5\Files
input string InpSymbole        = "ESSAI_SC";            // Nom du symbole personnalise
input string InpGroupe         = "ScalpIA";             // Groupe (dossier) du symbole
input int    InpDigits         = 2;                     // Nombre de decimales des prix
input double InpTailleContrat  = 1.0;                   // Taille du contrat (unites par lot)
input string InpDevise         = "USD";                 // Devise de base, de profit et de marge
input double InpVolumeMin      = 0.01;                  // Volume minimal (lots)
input double InpVolumePas      = 0.01;                  // Pas de volume (lots)
input double InpVolumeMax      = 100.0;                 // Volume maximal (lots)
input int    InpModeCalcul     = 4;                     // Mode de calcul (4 = SYMBOL_CALC_MODE_CFDLEVERAGE)
input int    InpDecalageSec    = 0;                     // Decalage ajoute aux temps (secondes)
input bool   InpPurger         = true;                  // Effacer l'historique existant du symbole avant l'import
input string InpFichierResultat= "scalpia\\import_resultat.txt"; // Compte rendu ecrit dans MQL5\Files
input string InpFichierBinaire = "";                     // Si non vide : copie binaire des ticks dans Common\Files (pour le mode "calculs mathematiques")
input bool   InpSupprimer      = false;                  // true = supprimer le symbole (et tout son historique) au lieu d'importer

#define TAILLE_BLOC   (8*1024*1024)   // lecture du fichier par blocs de 8 Mo
#define MS_PAR_JOUR   86400000

//--- compteurs globaux
long   g_lus        = 0;   // lignes de ticks lues
long   g_ecrits     = 0;   // ticks acceptes par CustomTicksReplace
long   g_rejetes    = 0;   // lignes invalides (prix <= 0, ask < bid, format)
long   g_horsOrdre  = 0;   // ticks dont le temps recule (ignores)
long   g_premierMs  = 0;
long   g_dernierMs  = 0;
int    g_jours      = 0;
string g_erreur     = "";
int    g_refus      = 0;   // proprietes du symbole refusees par le terminal

//--- format du fichier binaire optionnel : 24 octets par tick
struct TickSimple
  {
   long   ms;     // temps en millisecondes depuis 1970
   double bid;
   double ask;
  };
TickSimple g_simples[];    // les memes ticks, au format binaire simple
int        g_hBinaire=INVALID_HANDLE;

MqlTick g_ticks[];         // ticks de la journee en cours
int     g_nb = 0;          // nombre de ticks dans g_ticks
long    g_jourCourant = -1;

//+------------------------------------------------------------------+
//| Ecrit le compte rendu (lu ensuite par le script shell)            |
//+------------------------------------------------------------------+
void EcrireResultat(const bool ok,const long barresM1,const double secondes)
  {
   int h=FileOpen(InpFichierResultat,FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(h==INVALID_HANDLE)
     {
      Print("Impossible d'ecrire le compte rendu ",InpFichierResultat," erreur ",GetLastError());
      return;
     }
   FileWriteString(h,"statut="+(ok?"OK":"ERREUR")+"\r\n");
   FileWriteString(h,"symbole="+InpSymbole+"\r\n");
   FileWriteString(h,"fichier="+InpFichier+"\r\n");
   FileWriteString(h,"ticks_lus="+IntegerToString(g_lus)+"\r\n");
   FileWriteString(h,"ticks_importes="+IntegerToString(g_ecrits)+"\r\n");
   FileWriteString(h,"lignes_rejetees="+IntegerToString(g_rejetes)+"\r\n");
   FileWriteString(h,"ticks_hors_ordre="+IntegerToString(g_horsOrdre)+"\r\n");
   FileWriteString(h,"jours="+IntegerToString(g_jours)+"\r\n");
   FileWriteString(h,"premier_ms="+IntegerToString(g_premierMs)+"\r\n");
   FileWriteString(h,"dernier_ms="+IntegerToString(g_dernierMs)+"\r\n");
   FileWriteString(h,"premier="+TimeToString((datetime)(g_premierMs/1000),TIME_DATE|TIME_SECONDS)+"\r\n");
   FileWriteString(h,"dernier="+TimeToString((datetime)(g_dernierMs/1000),TIME_DATE|TIME_SECONDS)+"\r\n");
   FileWriteString(h,"barres_M1="+IntegerToString(barresM1)+"\r\n");
   FileWriteString(h,"proprietes_refusees="+IntegerToString(g_refus)+"\r\n");
   FileWriteString(h,"fichier_binaire="+InpFichierBinaire+"\r\n");
   //--- relecture de ce que le terminal a vraiment enregistre pour le symbole
   FileWriteString(h,"lu_digits="+IntegerToString(SymbolInfoInteger(InpSymbole,SYMBOL_DIGITS))+"\r\n");
   FileWriteString(h,"lu_point="+DoubleToString(SymbolInfoDouble(InpSymbole,SYMBOL_POINT),8)+"\r\n");
   FileWriteString(h,"lu_taille_contrat="+DoubleToString(SymbolInfoDouble(InpSymbole,SYMBOL_TRADE_CONTRACT_SIZE),4)+"\r\n");
   FileWriteString(h,"lu_tick_size="+DoubleToString(SymbolInfoDouble(InpSymbole,SYMBOL_TRADE_TICK_SIZE),8)+"\r\n");
   FileWriteString(h,"lu_tick_value="+DoubleToString(SymbolInfoDouble(InpSymbole,SYMBOL_TRADE_TICK_VALUE),8)+"\r\n");
   FileWriteString(h,"lu_volume_min="+DoubleToString(SymbolInfoDouble(InpSymbole,SYMBOL_VOLUME_MIN),4)+"\r\n");
   FileWriteString(h,"lu_volume_pas="+DoubleToString(SymbolInfoDouble(InpSymbole,SYMBOL_VOLUME_STEP),4)+"\r\n");
   FileWriteString(h,"lu_devise_profit="+SymbolInfoString(InpSymbole,SYMBOL_CURRENCY_PROFIT)+"\r\n");
   FileWriteString(h,"lu_mode_calcul="+IntegerToString(SymbolInfoInteger(InpSymbole,SYMBOL_TRADE_CALC_MODE))+"\r\n");
   FileWriteString(h,"lu_chemin="+SymbolInfoString(InpSymbole,SYMBOL_PATH)+"\r\n");
   FileWriteString(h,"duree_s="+DoubleToString(secondes,1)+"\r\n");
   FileWriteString(h,"erreur="+g_erreur+"\r\n");
   FileClose(h);
  }

//+------------------------------------------------------------------+
//| Reglage d'une propriete du symbole ; ecrit dans le journal en cas  |
//| de refus (le nom de la propriete et le code d'erreur)             |
//+------------------------------------------------------------------+
void RegleI(const string nom,const ENUM_SYMBOL_INFO_INTEGER prop,const long valeur)
  {
   ResetLastError();
   if(!CustomSymbolSetInteger(InpSymbole,prop,valeur))
     { g_refus++; PrintFormat("Propriete refusee : %s=%I64d (erreur %d)",nom,valeur,GetLastError()); }
  }
void RegleD(const string nom,const ENUM_SYMBOL_INFO_DOUBLE prop,const double valeur)
  {
   ResetLastError();
   if(!CustomSymbolSetDouble(InpSymbole,prop,valeur))
     { g_refus++; PrintFormat("Propriete refusee : %s=%g (erreur %d)",nom,valeur,GetLastError()); }
  }
void RegleS(const string nom,const ENUM_SYMBOL_INFO_STRING prop,const string valeur)
  {
   ResetLastError();
   if(!CustomSymbolSetString(InpSymbole,prop,valeur))
     { g_refus++; PrintFormat("Propriete refusee : %s=%s (erreur %d)",nom,valeur,GetLastError()); }
  }

//+------------------------------------------------------------------+
//| Cree le symbole s'il n'existe pas et regle ses proprietes         |
//+------------------------------------------------------------------+
bool PreparerSymbole()
  {
   bool personnalise=false;
   if(!SymbolExist(InpSymbole,personnalise))
     {
      ResetLastError();
      if(!CustomSymbolCreate(InpSymbole,InpGroupe,NULL))
        {
         g_erreur=StringFormat("CustomSymbolCreate(%s) a echoue, erreur %d",InpSymbole,GetLastError());
         return(false);
        }
      Print("Symbole personnalise cree : ",InpSymbole);
     }
   else if(!personnalise)
     {
      g_erreur="Le symbole "+InpSymbole+" existe deja et n'est PAS un symbole personnalise";
      return(false);
     }

   double point=MathPow(10.0,-InpDigits);
   RegleS("SYMBOL_DESCRIPTION",SYMBOL_DESCRIPTION,"ScalpIA - ticks importes de "+InpFichier);
   RegleI("SYMBOL_DIGITS",SYMBOL_DIGITS,InpDigits);
   RegleD("SYMBOL_POINT",SYMBOL_POINT,point);
   RegleD("SYMBOL_TRADE_TICK_SIZE",SYMBOL_TRADE_TICK_SIZE,point);
   RegleD("SYMBOL_TRADE_CONTRACT_SIZE",SYMBOL_TRADE_CONTRACT_SIZE,InpTailleContrat);
   RegleS("SYMBOL_CURRENCY_BASE",SYMBOL_CURRENCY_BASE,InpDevise);
   RegleS("SYMBOL_CURRENCY_PROFIT",SYMBOL_CURRENCY_PROFIT,InpDevise);
   RegleS("SYMBOL_CURRENCY_MARGIN",SYMBOL_CURRENCY_MARGIN,InpDevise);
   RegleI("SYMBOL_TRADE_CALC_MODE",SYMBOL_TRADE_CALC_MODE,InpModeCalcul);
   RegleI("SYMBOL_CHART_MODE",SYMBOL_CHART_MODE,SYMBOL_CHART_MODE_BID);
   RegleI("SYMBOL_TRADE_MODE",SYMBOL_TRADE_MODE,SYMBOL_TRADE_MODE_FULL);
   RegleI("SYMBOL_TRADE_EXEMODE",SYMBOL_TRADE_EXEMODE,SYMBOL_TRADE_EXECUTION_MARKET);
   RegleI("SYMBOL_SPREAD_FLOAT",SYMBOL_SPREAD_FLOAT,true);
   RegleI("SYMBOL_TRADE_STOPS_LEVEL",SYMBOL_TRADE_STOPS_LEVEL,0);
   RegleI("SYMBOL_TRADE_FREEZE_LEVEL",SYMBOL_TRADE_FREEZE_LEVEL,0);
   RegleI("SYMBOL_SWAP_MODE",SYMBOL_SWAP_MODE,SYMBOL_SWAP_MODE_DISABLED);
   //--- l'ordre compte : sur un symbole tout neuf le volume maximal vaut 0, et le
   //    terminal refuse alors un volume minimal plus grand (erreur 5308)
   RegleD("SYMBOL_VOLUME_MAX",SYMBOL_VOLUME_MAX,InpVolumeMax);
   RegleD("SYMBOL_VOLUME_STEP",SYMBOL_VOLUME_STEP,InpVolumePas);
   RegleD("SYMBOL_VOLUME_MIN",SYMBOL_VOLUME_MIN,InpVolumeMin);

   //--- seances de cotation et de negociation : 24 h sur 24, 7 jours sur 7
   //    (les heures reelles viennent des ticks eux-memes)
   for(int j=0; j<7; j++)
     {
      ENUM_DAY_OF_WEEK jour=(ENUM_DAY_OF_WEEK)j;
      CustomSymbolSetSessionQuote(InpSymbole,jour,0,(datetime)0,(datetime)86400);
      CustomSymbolSetSessionTrade(InpSymbole,jour,0,(datetime)0,(datetime)86400);
     }

   if(!SymbolSelect(InpSymbole,true))
      PrintFormat("Attention : SymbolSelect(%s) a echoue, erreur %d",InpSymbole,GetLastError());
   return(true);
  }

//+------------------------------------------------------------------+
//| Envoie les ticks de la journee en cours dans la base du terminal  |
//+------------------------------------------------------------------+
bool ViderJournee()
  {
   if(g_nb<=0) return(true);
   long debut=g_jourCourant*MS_PAR_JOUR;
   long fin  =debut+MS_PAR_JOUR-1;
   ResetLastError();
   int n=CustomTicksReplace(InpSymbole,debut,fin,g_ticks,(uint)g_nb);
   if(n<0)
     {
      g_erreur=StringFormat("CustomTicksReplace a echoue le %s, erreur %d",
                            TimeToString((datetime)(debut/1000),TIME_DATE),GetLastError());
      return(false);
     }
   if(g_hBinaire!=INVALID_HANDLE)
     {
      if(FileWriteArray(g_hBinaire,g_simples,0,g_nb)!=(uint)g_nb)
        {
         g_erreur=StringFormat("Ecriture du fichier binaire impossible, erreur %d",GetLastError());
         return(false);
        }
     }
   g_ecrits+=n;
   g_jours++;
   g_nb=0;
   return(true);
  }

//+------------------------------------------------------------------+
//| Ajoute un tick lu ; change de journee si besoin                   |
//+------------------------------------------------------------------+
bool AjouterTick(const long ms,const double bid,const double ask)
  {
   g_lus++;
   if(ms<=0 || bid<=0.0 || ask<bid)
     {
      g_rejetes++;
      return(true);
     }
   long t=ms+(long)InpDecalageSec*1000;
   if(t<g_dernierMs)
     {
      g_horsOrdre++;      // le temps recule : tick ignore (la base exige un ordre croissant)
      return(true);
     }
   long jour=t/MS_PAR_JOUR;
   if(jour!=g_jourCourant)
     {
      if(!ViderJournee()) return(false);
      g_jourCourant=jour;
     }
   if(g_nb>=ArraySize(g_ticks))
     {
      ArrayResize(g_ticks,g_nb+262144,262144);
      ArrayResize(g_simples,g_nb+262144,262144);
     }
   g_simples[g_nb].ms =t;
   g_simples[g_nb].bid=bid;
   g_simples[g_nb].ask=ask;
   g_ticks[g_nb].time       =(datetime)(t/1000);
   g_ticks[g_nb].time_msc   =t;
   g_ticks[g_nb].bid        =bid;
   g_ticks[g_nb].ask        =ask;
   g_ticks[g_nb].last       =0.0;
   g_ticks[g_nb].volume     =0;
   g_ticks[g_nb].volume_real=0.0;
   g_ticks[g_nb].flags      =TICK_FLAG_BID|TICK_FLAG_ASK;
   g_nb++;
   if(g_premierMs==0) g_premierMs=t;
   g_dernierMs=t;
   return(true);
  }

//+------------------------------------------------------------------+
//| Lit le CSV par blocs et decoupe les lignes "a la main" (rapide)   |
//+------------------------------------------------------------------+
bool LireFichier()
  {
   ResetLastError();
   int h=FileOpen(InpFichier,FILE_READ|FILE_BIN|FILE_SHARE_READ);
   if(h==INVALID_HANDLE)
     {
      g_erreur=StringFormat("Ouverture de MQL5\\Files\\%s impossible, erreur %d",InpFichier,GetLastError());
      return(false);
     }
   uchar bloc[];
   ArrayResize(bloc,TAILLE_BLOC);

   //--- etat de l'analyse d'une ligne
   int    champ=0;          // 0 = temps, 1 = bid, 2 = ask
   long   entier=0;         // chiffres accumules (sans le point)
   int    decimales=-1;     // -1 = pas encore de point, sinon nombre de chiffres apres le point
   bool   ligneValide=true; // faux si un caractere inattendu a ete vu
   bool   ligneVide=true;
   long   ms=0;
   double bid=0.0,ask=0.0;
   double puissance[19];
   puissance[0]=1.0;
   for(int k=1; k<19; k++) puissance[k]=puissance[k-1]*10.0;

   bool fini=false;
   while(!fini && !IsStopped())
     {
      uint lu=FileReadArray(h,bloc,0,TAILLE_BLOC);
      if(lu==0)
        {
         fini=true;
         // derniere ligne sans retour a la ligne : on la termine artificiellement
         bloc[0]='\n';
         lu=1;
        }
      for(uint i=0; i<lu; i++)
        {
         uchar c=bloc[i];
         if(c>='0' && c<='9')
           {
            entier=entier*10+(c-'0');
            if(decimales>=0) decimales++;
            ligneVide=false;
           }
         else if(c=='.')
           {
            if(decimales<0) decimales=0; else ligneValide=false;
           }
         else if(c==',' || c==';' || c=='\t' || c=='\n')
           {
            double valeur=(decimales>0 && decimales<19) ? (double)entier/puissance[decimales] : (double)entier;
            if(champ==0)      ms =entier;
            else if(champ==1) bid=valeur;
            else if(champ==2) ask=valeur;
            if(c=='\n')
              {
               if(!ligneVide)
                 {
                  if(ligneValide && champ>=2)
                    {
                     if(!AjouterTick(ms,bid,ask)) { FileClose(h); return(false); }
                    }
                  else if(ligneValide) { g_lus++; g_rejetes++; }
                  // ligne non valide = en-tete ou texte : ignoree sans la compter
                 }
               champ=0; ligneValide=true; ligneVide=true; ms=0; bid=0.0; ask=0.0;
              }
            else
               champ++;
            entier=0; decimales=-1;
           }
         else if(c=='\r' || c==' ')
           {
            // ignore
           }
         else
            ligneValide=false;   // lettre, guillemet, signe... : ce n'est pas une ligne de tick
        }
     }
   FileClose(h);
   return(ViderJournee());
  }

//+------------------------------------------------------------------+
//| Supprime le symbole personnalise et tout son historique           |
//+------------------------------------------------------------------+
bool SupprimerSymbole()
  {
   bool personnalise=false;
   if(!SymbolExist(InpSymbole,personnalise))
     {
      Print("Symbole deja absent : ",InpSymbole);
      return(true);
     }
   if(!personnalise)
     {
      g_erreur="Le symbole "+InpSymbole+" n'est PAS un symbole personnalise : on n'y touche pas";
      return(false);
     }
   datetime finTemps=D'3000.01.01 00:00:00';
   int nb=CustomRatesDelete(InpSymbole,0,finTemps);
   int nt=CustomTicksDelete(InpSymbole,0,(long)finTemps*1000);
   PrintFormat("Purge : %d barres et %d ticks effaces",nb,nt);
   SymbolSelect(InpSymbole,false);      // il faut le retirer de la liste "Market Watch" avant
   ResetLastError();
   if(!CustomSymbolDelete(InpSymbole))
     {
      g_erreur=StringFormat("CustomSymbolDelete(%s) a echoue, erreur %d",InpSymbole,GetLastError());
      return(false);
     }
   Print("Symbole personnalise supprime : ",InpSymbole);
   return(true);
  }

//+------------------------------------------------------------------+
void OnStart()
  {
   ulong t0=GetMicrosecondCount();
   if(InpSupprimer)
     {
      bool fait=SupprimerSymbole();
      int hs=FileOpen(InpFichierResultat,FILE_WRITE|FILE_TXT|FILE_ANSI);
      if(hs!=INVALID_HANDLE)
        {
         FileWriteString(hs,"statut="+(fait?"OK":"ERREUR")+"\r\n");
         FileWriteString(hs,"action=suppression\r\n");
         FileWriteString(hs,"symbole="+InpSymbole+"\r\n");
         FileWriteString(hs,"erreur="+g_erreur+"\r\n");
         FileClose(hs);
        }
      if(!fait) Print("ImporterTicks ERREUR : ",g_erreur);
      return;
     }
   PrintFormat("ImporterTicks : fichier=%s symbole=%s digits=%d contrat=%.4f devise=%s purge=%s",
               InpFichier,InpSymbole,InpDigits,InpTailleContrat,InpDevise,(InpPurger?"oui":"non"));

   bool ok=PreparerSymbole();
   if(ok && InpPurger)
     {
      // on efface tout l'historique existant (barres puis ticks) pour repartir propre
      datetime finTemps=D'3000.01.01 00:00:00';
      int nb=CustomRatesDelete(InpSymbole,0,finTemps);
      int nt=CustomTicksDelete(InpSymbole,0,(long)finTemps*1000);
      PrintFormat("Purge : %d barres et %d ticks effaces",nb,nt);
     }
   if(ok && InpFichierBinaire!="")
     {
      ResetLastError();
      g_hBinaire=FileOpen(InpFichierBinaire,FILE_WRITE|FILE_BIN|FILE_COMMON);
      if(g_hBinaire==INVALID_HANDLE)
        {
         ok=false;
         g_erreur=StringFormat("Creation de Common\\Files\\%s impossible, erreur %d",InpFichierBinaire,GetLastError());
        }
     }
   if(ok) ok=LireFichier();
   if(g_hBinaire!=INVALID_HANDLE) { FileClose(g_hBinaire); g_hBinaire=INVALID_HANDLE; }
   if(ok && g_ecrits<=0)
     {
      ok=false;
      g_erreur="Aucun tick importe (fichier vide ou format non reconnu)";
     }

   //--- on attend que le terminal ait construit les barres M1 a partir des ticks
   long barres=0;
   if(ok)
     {
      datetime de=(datetime)(g_premierMs/1000);
      datetime a =(datetime)(g_dernierMs/1000)+60;
      for(int essai=0; essai<120 && !IsStopped(); essai++)
        {
         MqlRates r[];
         ResetLastError();
         int n=CopyRates(InpSymbole,PERIOD_M1,de,a,r);
         if(n>0) { barres=n; break; }
         Sleep(500);
        }
      if(barres<=0)
        {
         ok=false;
         g_erreur="Ticks importes mais aucune barre M1 visible apres 60 s";
        }
     }

   double secondes=(double)(GetMicrosecondCount()-t0)/1000000.0;
   EcrireResultat(ok,barres,secondes);
   if(ok)
      PrintFormat("ImporterTicks OK : %I64d ticks lus, %I64d importes, %I64d rejetes, %I64d hors ordre, %d jours, %I64d barres M1, %.1f s",
                  g_lus,g_ecrits,g_rejetes,g_horsOrdre,g_jours,barres,secondes);
   else
      Print("ImporterTicks ERREUR : ",g_erreur);
  }
//+------------------------------------------------------------------+
