// The model behind "the street".
//
// 23 neighbours each have a favourite colour for their house. Tastes differ: some colours
// are liked by many, some by few (LIKE = how many in a hundred pick each colour on their own).
// A design assistant gives everybody the same suggestion: the most liked colour. Each
// neighbour accepts it with probability `level`, and otherwise keeps their own favourite.
const StreetModel = (() => {
  const COLORS = [
    { name: 'כחול', hex: '#2f7fe0' }, { name: 'אדום', hex: '#e5484d' }, { name: 'צהוב', hex: '#f2c230' },
    { name: 'ירוק', hex: '#2e9d57' }, { name: 'כתום', hex: '#f28b30' }, { name: 'ורוד', hex: '#ee7fac' },
    { name: 'סגול', hex: '#8e4ec6' }, { name: 'טורקיז', hex: '#12a594' }, { name: 'חום', hex: '#9a6b4b' },
    { name: 'ליים', hex: '#99c13c' },
  ];
  const LIKE = [22, 16, 13, 11, 9, 8, 7, 6, 5, 3], N = 23, SUGGESTED = 0;

  function street(rand) {
    const own = [], draw = [], order = [];
    for (let i = 0; i < N; i++) {
      let u = rand() * 100, k = 0;
      while (u > LIKE[k]) { u -= LIKE[k]; k++; }
      own.push(k); draw.push(rand()); order.push(i);
    }
    for (let i = N - 1; i > 0; i--) { const j = Math.floor(rand() * (i + 1)); [order[i], order[j]] = [order[j], order[i]]; }
    return { own, draw, order };
  }
  // every neighbour's colour once the assistant is around
  const after = (st, level) => st.own.map((c, i) => st.draw[i] < level ? SUGGESTED : c);
  const distinct = list => new Set(list).size;

  return { COLORS, LIKE, N, SUGGESTED, street, after, distinct };
})();
if (typeof module !== 'undefined') module.exports = StreetModel;
