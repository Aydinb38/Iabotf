// Jumeau MQL5 de boucles.py : memes operations, meme ordre, tout en double. Les poids sont ranges entree par entree.
// Normalisation : absent (NaN) ou infini vaut 0 ; sinon (x-centre)/echelle, coupe entre -borne et +borne.
double L_Normaliser(const double v,const double centre,const double echelle,const double borne)
  {
   if(!(v>=-DBL_MAX && v<=DBL_MAX)) return(0.0);
   const double t=(v-centre)/echelle;
   return((t<-borne) ? -borne : ((t>borne) ? borne : t));
  }
double L_Temoin(const double v) { return((v>=-DBL_MAX && v<=DBL_MAX) ? 0.0 : 1.0); }
void L_Couche(const double &e[],const int de,const int ne,const double &w[],const int pw,double &r[],const int dr,const int ns)
  {
   for(int j=0;j<ne;j++)
     {
      const double x=e[de+j];
      const int q=pw+j*ns;
      for(int k=0;k<ns;k++) r[dr+k]+=w[q+k]*x;
     }
  }
void L_Activer(double &r[],const int d,const int n,const int act)
  {
   const int fin=d+n;
   if(act==0) { for(int k=d;k<fin;k++) { const double t=r[k]; r[k]=(t>0.0) ? t : 0.0; } }
   else if(act==1) { for(int k=d;k<fin;k++) { const double t=r[k]; r[k]=(t>0.0) ? t : 0.01*t; } }
   else if(act==2) { for(int k=d;k<fin;k++) { const double t=r[k]; r[k]=1.0-2.0/(L_Exp(2.0*t)+1.0); } }
   else if(act==3) { for(int k=d;k<fin;k++) { const double t=r[k]; r[k]=1.0/(1.0+L_Exp(-t)); } }
  }
