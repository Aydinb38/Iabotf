// Un objet du carnet peut changer sur plusieurs appareils, parfois sans réseau. Chaque valeur porte donc l'heure du geste qui
// l'a écrite, rangée dans « maj » : { paye: 12, maj: { paye: 1767200000000 } }. Valeur par valeur, la plus récente gagne.
// Une valeur sans heure (corrigée hors de l'appli) compte comme la plus vieille.

/** Donne la même heure à toutes ces valeurs. */
export const dater = (valeurs, heure) => ({ ...valeurs, maj: Object.fromEntries(Object.keys(valeurs).map((cle) => [cle, heure])) });

/** L'heure du dernier changement d'une ligne. 0 si elle n'existe pas. */
export const derniere = (ligne) => Math.max(0, ...Object.values(ligne?.maj ?? {}));

/** Ce que b a de plus récent que a, ou null. */
export function plusRecent(a, b) {
  const cles = Object.keys(b.maj ?? {}).filter((cle) => b.maj[cle] > (a?.maj?.[cle] ?? 0));
  const garder = (o) => Object.fromEntries(cles.map((cle) => [cle, o[cle]]));
  return cles.length ? { ...garder(b), maj: garder(b.maj) } : null;
}

/** a et b réunis, chaque valeur dans sa version la plus récente. */
export function fondre(a, b) {
  const neuf = plusRecent(a, b);
  return neuf ? { ...a, ...neuf, maj: { ...a?.maj, ...neuf.maj } } : a;
}
