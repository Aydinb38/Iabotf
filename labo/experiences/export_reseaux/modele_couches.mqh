// z : entrees deja normalisees. Rend le score brut.
double P_Reseau(const double &z[],const int debut,const int act)
  {
   double e[@LARGE@],r[@LARGE@];
   for(int j=0;j<P_tailles[0];j++) e[j]=z[debut+j];
   int p=0,b=0;
   for(int c=0;c<@NC@;c++)
     {
      const int ne=P_tailles[c],ns=P_tailles[c+1];
      for(int k=0;k<ns;k++) r[k]=P_biais[b+k];
      L_Couche(e,0,ne,P_poids,p,r,0,ns);
      p+=ne*ns;
      b+=ns;
      if(c<@NC@-1) L_Activer(r,0,ns,act);
      for(int k=0;k<ns;k++) e[k]=r[k];
     }
   return(e[0]);
  }
