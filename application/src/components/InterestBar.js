import { View, Text, Pressable, StyleSheet } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { FARVER } from '../theme';

// Laver teksten om ledige pladser, fx "4 af 6 pladser ledige" eller "Fuldtegnet".
function pladsTekst(samlede, optagede) {
  const total = Math.max(0, samlede ?? 0);
  const ledige = Math.max(0, total - (optagede ?? 0));
  if (total === 0) return null;
  if (ledige === 0) return 'Fuldtegnet';
  return `${ledige} af ${total} pladser ledige`;
}

// Laver afkastteksten, fx "5–7% forventet afkast".
function afkastTekst(min, max) {
  if (min == null || max == null) return null;
  const f = (t) => Number(t).toLocaleString('da-DK', { maximumFractionDigits: 1 });
  const spaend = Number(min) === Number(max) ? f(min) : `${f(min)}–${f(max)}`;
  return `${spaend}% forventet afkast`;
}

// Fast bjælke i bunden af skærmen med ledige pladser, afkast og knappen "Vis interesse".
export default function InterestBar({ property, onPress }) {
  const insets = useSafeAreaInsets();
  const pladser = pladsTekst(property.samlede_pladser, property.optagede_pladser);
  const afkast = afkastTekst(property.afkast_min_pct, property.afkast_max_pct);

  return (
    <View style={[styles.bar, { paddingBottom: Math.max(insets.bottom, 12) }]}>
      <View style={styles.info}>
        {pladser ? <Text style={styles.pladser}>{pladser}</Text> : null}
        {afkast ? <Text style={styles.afkast}>{afkast}</Text> : null}
      </View>
      <Pressable
        onPress={onPress}
        style={({ pressed }) => [styles.knap, pressed && styles.knapTrykket]}
        accessibilityRole="button"
      >
        <Text style={styles.knapTekst}>Vis interesse</Text>
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  bar: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 20,
    paddingTop: 12,
    backgroundColor: '#fff',
    borderTopWidth: 1,
    borderTopColor: FARVER.kortKant,
  },
  info: { flex: 1, paddingRight: 12 },
  pladser: { fontSize: 12, color: FARVER.tekstDaempet },
  afkast: { fontSize: 14, fontWeight: '700', color: FARVER.tekst, marginTop: 2 },
  knap: {
    backgroundColor: FARVER.tekst,
    borderRadius: 999,
    paddingHorizontal: 20,
    paddingVertical: 12,
  },
  knapTrykket: { opacity: 0.8 },
  knapTekst: { color: FARVER.kortBaggrund, fontSize: 15, fontWeight: '700' },
});
