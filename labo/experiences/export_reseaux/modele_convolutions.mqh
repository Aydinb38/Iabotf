double P_Sequence(const double &z[])
  {
   const int T=@T@,F=@F@,C=@C@,K=@K@;
   static double a[@T@*@LARGE@],r[@T@*@C@];
   for(int k=0;k<T*F;k++) a[k]=z[k];
   int ne=F,p=0;
   for(int c=0;c<@NC@;c++)
     {
      for(int t=0;t<T;t++)
        {
         for(int k=0;k<C;k++) r[t*C+k]=P_B[c*C+k];
         for(int q=0;q<K;q++)
           {
            const int u=t-q*P_dil[c];
            if(u>=0) L_Couche(a,u*ne,ne,P_W,p+q*ne*C,r,t*C,C);
           }
        }
      L_Activer(r,0,T*C,0);
      if(c>0) { for(int k=0;k<T*C;k++) r[k]=a[k]+r[k]; }
      for(int k=0;k<T*C;k++) a[k]=r[k];
      p+=K*ne*C;
      ne=C;
     }
   double v=P_bs[0];
   for(int k=0;k<C;k++) v+=P_ws[k]*a[(T-1)*C+k];
   for(int k=0;k<C;k++)
     {
      double m=0.0;
      for(int t=0;t<T;t++) m+=a[t*C+k];
      v+=P_ws[C+k]*(m/T);
     }
   return(v);
  }
