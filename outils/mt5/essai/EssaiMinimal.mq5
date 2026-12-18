//+------------------------------------------------------------------+
//|                                                 EssaiMinimal.mq5 |
//|  EA d'essai : sert uniquement a verifier la chaine MT5 sous Wine  |
//|  (compilation MetaEditor + testeur de strategie hors ligne).      |
//|  Ce n'est PAS une strategie : croisement de deux moyennes M1.     |
//+------------------------------------------------------------------+
#property copyright "ScalpIA - essai de chaine"
#property version   "1.00"
#property description "EA d'essai minimal (croisement de moyennes) pour valider compilation et testeur."

#include <Trade/Trade.mqh>

input int    InpPeriodeRapide = 10;        // Moyenne rapide (barres)
input int    InpPeriodeLente  = 30;        // Moyenne lente (barres)
input double InpLots          = 0.10;      // Volume par ordre
input int    InpStopPoints    = 3000;      // Stop en points
input int    InpTakePoints    = 3000;      // Objectif en points
input ulong  InpMagic         = 20261218;  // Numero magique

CTrade   g_trade;
int      g_hRapide = INVALID_HANDLE;
int      g_hLente  = INVALID_HANDLE;
datetime g_derniereBarre = 0;
long     g_nbTicks = 0;

//+------------------------------------------------------------------+
int OnInit()
  {
   if(InpPeriodeRapide<=0 || InpPeriodeLente<=InpPeriodeRapide)
     {
      Print("Parametres invalides : il faut 0 < rapide < lente");
      return(INIT_PARAMETERS_INCORRECT);
     }
   g_hRapide=iMA(_Symbol,PERIOD_M1,InpPeriodeRapide,0,MODE_SMA,PRICE_CLOSE);
   g_hLente =iMA(_Symbol,PERIOD_M1,InpPeriodeLente,0,MODE_SMA,PRICE_CLOSE);
   if(g_hRapide==INVALID_HANDLE || g_hLente==INVALID_HANDLE)
     {
      Print("Creation des moyennes impossible, erreur ",GetLastError());
      return(INIT_FAILED);
     }
   g_trade.SetExpertMagicNumber(InpMagic);
   g_trade.SetDeviationInPoints(50);
   PrintFormat("EssaiMinimal demarre sur %s : digits=%d point=%.5f volume_min=%.2f contrat=%.2f",
               _Symbol,_Digits,_Point,
               SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),
               SymbolInfoDouble(_Symbol,SYMBOL_TRADE_CONTRACT_SIZE));
   return(INIT_SUCCEEDED);
  }

//+------------------------------------------------------------------+
void OnDeinit(const int reason)
  {
   if(g_hRapide!=INVALID_HANDLE) IndicatorRelease(g_hRapide);
   if(g_hLente !=INVALID_HANDLE) IndicatorRelease(g_hLente);
   PrintFormat("EssaiMinimal termine : %I64d ticks recus, raison %d",g_nbTicks,reason);
  }

//+------------------------------------------------------------------+
//| Vrai si une position de cet EA existe sur le symbole              |
//+------------------------------------------------------------------+
bool PositionOuverte()
  {
   for(int i=PositionsTotal()-1; i>=0; i--)
     {
      ulong ticket=PositionGetTicket(i);
      if(ticket==0) continue;
      if(PositionGetString(POSITION_SYMBOL)==_Symbol &&
         (ulong)PositionGetInteger(POSITION_MAGIC)==InpMagic)
         return(true);
     }
   return(false);
  }

//+------------------------------------------------------------------+
void OnTick()
  {
   g_nbTicks++;
   // On ne decide qu'une fois par nouvelle barre M1
   datetime barre=iTime(_Symbol,PERIOD_M1,0);
   if(barre==g_derniereBarre) return;
   g_derniereBarre=barre;

   double rapide[],lente[];
   ArraySetAsSeries(rapide,true);
   ArraySetAsSeries(lente,true);
   // barres 1 et 2 : les deux dernieres barres terminees
   if(CopyBuffer(g_hRapide,0,1,2,rapide)!=2) return;
   if(CopyBuffer(g_hLente ,0,1,2,lente )!=2) return;

   bool croiseHaut=(rapide[1]<=lente[1] && rapide[0]>lente[0]);
   bool croiseBas =(rapide[1]>=lente[1] && rapide[0]<lente[0]);
   if(!croiseHaut && !croiseBas) return;
   if(PositionOuverte()) return;

   MqlTick t;
   if(!SymbolInfoTick(_Symbol,t)) return;
   double sl,tp;
   if(croiseHaut)
     {
      sl=NormalizeDouble(t.ask-InpStopPoints*_Point,_Digits);
      tp=NormalizeDouble(t.ask+InpTakePoints*_Point,_Digits);
      g_trade.Buy(InpLots,_Symbol,0.0,sl,tp,"essai achat");
     }
   else
     {
      sl=NormalizeDouble(t.bid+InpStopPoints*_Point,_Digits);
      tp=NormalizeDouble(t.bid-InpTakePoints*_Point,_Digits);
      g_trade.Sell(InpLots,_Symbol,0.0,sl,tp,"essai vente");
     }
  }
//+------------------------------------------------------------------+
