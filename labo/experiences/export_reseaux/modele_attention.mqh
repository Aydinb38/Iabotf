void P_NormeInterne(const double &h[],const int dg,double &a[])
  {
   const int T=@T@,D=@D@;
   for(int t=0;t<T;t++)
     {
      double m=0.0,v=0.0;
      for(int k=0;k<D;k++) m+=h[t*D+k];
      m=m/D;
      for(int k=0;k<D;k++) { const double e=h[t*D+k]-m; v+=e*e; }
      const double e=MathSqrt(v/D+0.00001);
      for(int k=0;k<D;k++) a[t*D+k]=(h[t*D+k]-m)/e*P_G[dg+k]+P_G[dg+D+k];
     }
  }
double P_Sequence(const double &z[])
  {
   const int T=@T@,F=@F@,D=@D@,M=@M@,L=D/M,DD=D*D,TD=T*D;
   static double h[@T@*@D@],a[@T@*@D@],qkv[3*@T@*@D@],o[@T@*@D@],r[2*@D@],p[@T@];
   const double rac=MathSqrt((double)L);
   for(int t=0;t<T;t++)
     {
      for(int k=0;k<D;k++) h[t*D+k]=P_P[t*D+k];
      L_Couche(z,t*F,F,P_WE,0,h,t*D,D);
     }
   P_NormeInterne(h,0,a);
   for(int k=0;k<3*TD;k++) qkv[k]=0.0;
   for(int t=0;t<T;t++)
      for(int q=0;q<3;q++) L_Couche(a,t*D,D,P_WQ,q*DD,qkv,q*TD+t*D,D);
   for(int k=0;k<TD;k++) o[k]=0.0;
   for(int m=0;m<M;m++)
      for(int t=0;t<T;t++)
        {
         double haut=0.0;
         for(int u=0;u<T;u++)
           {
            double v=0.0;
            for(int k=m*L;k<(m+1)*L;k++) v+=qkv[t*D+k]*qkv[TD+u*D+k];
            v=v/rac;
            p[u]=v;
            if(u==0 || v>haut) haut=v;
           }
         double total=0.0;
         for(int u=0;u<T;u++) { p[u]=L_Exp(p[u]-haut); total+=p[u]; }
         for(int u=0;u<T;u++)
           {
            const double v=p[u]/total;
            for(int k=m*L;k<(m+1)*L;k++) o[t*D+k]+=v*qkv[2*TD+u*D+k];
           }
        }
   for(int t=0;t<T;t++) L_Couche(o,t*D,D,P_WO,0,h,t*D,D);
   P_NormeInterne(h,2*D,a);
   for(int t=0;t<T;t++)
     {
      for(int k=0;k<2*D;k++) r[k]=P_B1[k];
      L_Couche(a,t*D,D,P_W1,0,r,0,2*D);
      L_Activer(r,0,2*D,0);
      for(int k=0;k<D;k++) h[t*D+k]+=P_B2[k];
      L_Couche(r,0,2*D,P_W2,0,h,t*D,D);
     }
   P_NormeInterne(h,4*D,a);
   double v=P_bs[0];
   for(int k=0;k<D;k++)
     {
      double m=0.0;
      for(int t=0;t<T;t++) m+=a[t*D+k];
      v+=P_ws[k]*(m/T);
     }
   return(v);
  }
