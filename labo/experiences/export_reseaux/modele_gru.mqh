double P_Sequence(const double &z[])
  {
   const int T=@T@,F=@F@,H=@H@,FH=F*H,HH=H*H;
   double h[@H@],pz[@H@],pr[@H@],pn[@H@],rh[@H@];
   for(int k=0;k<H;k++) h[k]=0.0;
   for(int t=0;t<T;t++)
     {
      for(int k=0;k<H;k++) { pz[k]=P_B[k]; pr[k]=P_B[H+k]; pn[k]=P_B[2*H+k]; }
      L_Couche(z,t*F,F,P_W,0,pz,0,H);
      L_Couche(h,0,H,P_U,0,pz,0,H);
      L_Couche(z,t*F,F,P_W,FH,pr,0,H);
      L_Couche(h,0,H,P_U,HH,pr,0,H);
      L_Activer(pz,0,H,3);
      L_Activer(pr,0,H,3);
      for(int k=0;k<H;k++) rh[k]=pr[k]*h[k];
      L_Couche(z,t*F,F,P_W,2*FH,pn,0,H);
      L_Couche(rh,0,H,P_U,2*HH,pn,0,H);
      L_Activer(pn,0,H,2);
      for(int k=0;k<H;k++) h[k]=(1.0-pz[k])*pn[k]+pz[k]*h[k];
     }
   double r=P_bs[0];
   for(int k=0;k<H;k++) r+=P_ws[k]*h[k];
   return(r);
  }
