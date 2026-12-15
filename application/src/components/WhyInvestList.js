import { View, Text, StyleSheet } from 'react-native';

import { FARVER, labelStil } from '../theme';

// Viser grundene til at investere som en liste med grønne flueben. Vises ikke, hvis der ingen er.
export default function WhyInvestList({ fordele }) {
  if (!Array.isArray(fordele) || fordele.length === 0) {
    return null;
  }

  return (
    <View style={styles.wrapper}>
      <Text style={labelStil}>Hvorfor dette projekt</Text>
      {fordele.map((fordel) => (
        <View key={fordel} style={styles.raekke}>
          <Text style={styles.flueben}>✓</Text>
          <Text style={styles.tekst}>{fordel}</Text>
        </View>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  wrapper: { marginTop: 24 },
  raekke: { flexDirection: 'row', alignItems: 'flex-start', marginTop: 10 },
  flueben: { color: FARVER.groen, fontSize: 15, fontWeight: '700', width: 22 },
  tekst: { flex: 1, fontSize: 15, lineHeight: 21, color: FARVER.tekst },
});
