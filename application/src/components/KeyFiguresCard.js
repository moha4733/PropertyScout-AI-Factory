import { View, Text, StyleSheet } from 'react-native';

import { SERIF, FARVER, kortStil, labelStil, stregStil } from '../theme';

// Formaterer et tal på dansk, fx 5.5 -> "5,5".
function formatTal(tal, decimaler = 1) {
  return Number(tal).toLocaleString('da-DK', { maximumFractionDigits: decimaler });
}

// Viser et beløb kort: 1.900.000 -> "1,9 mio. kr.", under en million vises det fulde beløb.
function formatBeloeb(beloeb) {
  if (beloeb == null) {
    return 'Ikke oplyst';
  }
  if (beloeb >= 1000000) {
    return `${formatTal(beloeb / 1000000)} mio. kr.`;
  }
  return `${formatTal(beloeb, 0)} kr.`;
}

// Viser afkastet som et spænd, fx "5–7%", eller ét tal hvis min og max er ens.
function formatAfkast(min, max) {
  if (min == null || max == null) {
    return null;
  }
  if (Number(min) === Number(max)) {
    return `${formatTal(min)}%`;
  }
  return `${formatTal(min)}–${formatTal(max)}%`;
}

// Runder til nærmeste 100 kr., så tallet ikke ser mere præcist ud, end et estimat er.
function rundTil100(tal) {
  return Math.round(tal / 100) * 100;
}

// Beregner forventet afkast pr. plads om året (beløb ÷ pladser × afkast%), som tekst.
function beregnAfkastPrPlads(beloeb, pladser, min, max) {
  if (beloeb == null || !pladser || min == null || max == null) {
    return null;
  }
  const prisPrPlads = Number(beloeb) / pladser;
  const lav = rundTil100((prisPrPlads * min) / 100).toLocaleString('da-DK');
  const hoej = rundTil100((prisPrPlads * max) / 100).toLocaleString('da-DK');
  return lav === hoej ? `${lav} kr.` : `${lav}–${hoej} kr.`;
}

// Kort med ejendommens nøgletal: forventet afkast som stort tal, samlet investering og afkast pr. plads.
export default function KeyFiguresCard({ navn, investeringsbeloeb, afkastMin, afkastMax, samledePladser }) {
  const afkast = formatAfkast(afkastMin, afkastMax);
  const afkastPrPlads = beregnAfkastPrPlads(
    investeringsbeloeb,
    samledePladser,
    afkastMin,
    afkastMax
  );

  return (
    <View style={kortStil}>
      <View style={styles.top}>
        <View style={styles.topTekst}>
          <Text style={styles.titel}>Nøgletal</Text>
          {navn ? <Text style={styles.undertitel}>{navn}</Text> : null}
        </View>
        <Text style={styles.maerke}>Estimat</Text>
      </View>

      <View style={stregStil} />

      <Text style={styles.hovedtal}>{afkast ?? 'Ikke oplyst'}</Text>
      <Text style={styles.hovedtalTekst}>forventet årligt afkast</Text>

      <View style={stregStil} />

      <View style={styles.kolonner}>
        <View style={styles.kolonne}>
          <Text style={labelStil}>Samlet investering</Text>
          <Text style={styles.vaerdi}>{formatBeloeb(investeringsbeloeb)}</Text>
        </View>
        {afkastPrPlads && (
          <View style={styles.kolonne}>
            <Text style={labelStil}>Afkast pr. plads om året</Text>
            <Text style={[styles.vaerdi, styles.groen]}>{afkastPrPlads}</Text>
          </View>
        )}
      </View>

      <View style={stregStil} />

      <Text style={styles.forbehold}>
        Afkastet er et estimat og er ikke garanteret. Det faktiske afkast kan blive højere eller lavere.
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  top: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-start' },
  topTekst: { flex: 1, paddingRight: 12 },
  titel: { fontFamily: SERIF, fontSize: 24, color: FARVER.tekst },
  undertitel: { fontSize: 14, color: FARVER.tekstDaempet, marginTop: 4 },
  maerke: {
    fontSize: 12,
    fontWeight: '600',
    color: FARVER.maerkeTekst,
    borderWidth: 1,
    borderColor: FARVER.maerkeKant,
    borderRadius: 999,
    paddingHorizontal: 12,
    paddingVertical: 4,
    overflow: 'hidden',
  },
  hovedtal: { fontFamily: SERIF, fontSize: 56, lineHeight: 62, color: FARVER.hovedtal },
  hovedtalTekst: { fontSize: 15, color: FARVER.tekstMellem, marginTop: 2 },
  kolonner: { flexDirection: 'row', gap: 16 },
  kolonne: { flex: 1 },
  vaerdi: { fontSize: 18, fontWeight: '700', color: FARVER.tekst, marginTop: 8 },
  groen: { color: FARVER.groen },
  forbehold: { fontSize: 12, lineHeight: 18, color: FARVER.tekstDaempet },
});
