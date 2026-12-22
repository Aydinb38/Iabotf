double P_Sequence(const double &z[])
  {
   const int T=@T@,F=@F@,H=@H@,FH=F*H,HH=H*H;
   double h[@H@],c[@H@],g[4*@H@];
   for(int k=0;k<H;k++) { h[k]=0.0; c[k]=0.0; }
   for(int t=0;t<T;t++)
     {
      for(int k=0;k<4*H;k++) g[k]=P_B[k];
      for(int q=0;q<4;q++)
        {
         L_Couche(z,t*F,F,P_W,q*FH,g,q*H,H);
         L_Couche(h,0,H,P_U,q*HH,g,q*H,H);
        }
      L_Activer(g,0,3*H,3);
      L_Activer(g,3*H,H,2);
      for(int k=0;k<H;k++) { c[k]=g[2*H+k]*c[k]+g[k]*g[3*H+k]; h[k]=c[k]; }
      L_Activer(h,0,H,2);
      for(int k=0;k<H;k++) h[k]=g[H+k]*h[k];
     }
   double r=P_bs[0];
   for(int k=0;k<H;k++) r+=P_ws[k]*h[k];
   return(r);
  }
