import { View, Text, StyleSheet } from 'react-native';

import { SERIF, FARVER, labelStil } from '../theme';

// De tre trin fra interesse til investering (JM godkender investorer uden for appen).
const TRIN = [
  { titel: 'Vis interesse', tekst: 'Udfyld formularen med navn og e-mail.' },
  { titel: 'JM kontakter dig', tekst: 'Du får en uforpligtende gennemgang af projektet.' },
  { titel: 'Bliv medinvestor', tekst: 'Når JM har godkendt dig, får du din plads.' },
];

// Viser "Sådan foregår det" som tre nummererede trin side om side.
export default function ProcessSteps() {
  return (
    <View style={styles.wrapper}>
      <Text style={labelStil}>Sådan foregår det</Text>
      <View style={styles.trin}>
        {TRIN.map((trin, i) => (
          <View key={trin.titel} style={styles.et}>
            <Text style={styles.nummer}>{i + 1}</Text>
            <Text style={styles.titel}>{trin.titel}</Text>
            <Text style={styles.tekst}>{trin.tekst}</Text>
          </View>
        ))}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  wrapper: { marginTop: 24 },
  trin: { flexDirection: 'row', gap: 12, marginTop: 12 },
  et: { flex: 1 },
  nummer: { fontFamily: SERIF, fontSize: 28, color: FARVER.hovedtal },
  titel: { fontSize: 14, fontWeight: '700', color: FARVER.tekst, marginTop: 2 },
  tekst: { fontSize: 12, lineHeight: 17, color: FARVER.tekstDaempet, marginTop: 4 },
});
