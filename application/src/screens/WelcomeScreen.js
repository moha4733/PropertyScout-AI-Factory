import { useCallback, useEffect, useState } from 'react';
import {
  ActivityIndicator,
  Image,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
  useWindowDimensions,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { getProperties } from '../services/properties';

const colors = {
  paper: '#F7F5F0',
  navy: '#102D42',
  teal: '#527F7B',
  muted: '#586970',
  line: '#E4E0D7',
  white: '#FFFFFF',
};

const formatDkk = (value) =>
  new Intl.NumberFormat('da-DK', {
    style: 'currency',
    currency: 'DKK',
    maximumFractionDigits: 0,
  }).format(Number(value) || 0);

function ArchitectureIllustration({ wide }) {
  return (
    <View style={[styles.artwork, wide && styles.wideArtwork]}>
      <Image
        accessible
        accessibilityLabel="Moderne nordisk bolig"
        source={require('../../assets/images/welcome-property.png')}
        resizeMode="cover"
        style={styles.artworkImage}
      />
      <View style={styles.artCaption}><Text style={styles.artCaptionText}>Arkitektur med omtanke</Text></View>
    </View>
  );
}

function BrandMark() {
  return (
    <View style={styles.brand}>
      <View style={styles.brandIcon}>
        <View style={styles.brandRoof} />
        <View style={styles.brandBuilding}>
          <View style={styles.brandWindow} /><View style={styles.brandWindow} />
          <View style={styles.brandWindow} /><View style={styles.brandWindow} />
        </View>
      </View>
      <Text style={styles.brandName}>PropertyScout</Text>
    </View>
  );
}

export default function WelcomeScreen({ navigation }) {
  const { width } = useWindowDimensions();
  const compact = width < 380;
  const [property, setProperty] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);
  const [showMore, setShowMore] = useState(false);

  const loadProperty = useCallback(async () => {
    setLoading(true);
    setError(false);
    try {
      const properties = await getProperties();
      setProperty(properties[0] || null);
    } catch (err) {
      console.warn('Kunne ikke hente ejendomsforhåndsvisning:', err?.message);
      setError(true);
      setProperty(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { loadProperty(); }, [loadProperty]);

  const range = property && (property.afkast_min_pct != null || property.afkast_max_pct != null)
    ? `${property.afkast_min_pct ?? '—'}–${property.afkast_max_pct ?? '—'}%`
    : '—';
  const canOpenProperty = !loading && Boolean(property?.id);

  return (
    <SafeAreaView style={styles.safeArea} edges={['top', 'bottom']}>
      <ScrollView contentContainerStyle={[styles.scrollContent, compact && styles.compactContent]} showsVerticalScrollIndicator={false}>
        <View style={[styles.content, width >= 760 && styles.wideContent]}>
          <View style={styles.header}><BrandMark /><Text style={styles.headerLabel}>EJENDOMSINVESTERING</Text></View>

          <View style={[styles.hero, width >= 760 && styles.wideHero]}>
            <View style={styles.heroCopy}>
              <View style={styles.eyebrow}><View style={styles.eyebrowDot} /><Text style={styles.eyebrowText}>EN NY MÅDE AT SE EJENDOMME PÅ</Text></View>
              <Text style={[styles.headline, compact && styles.compactHeadline]}>Invester smartere i ejendomme</Text>
              <Text style={styles.subtitle}>Udforsk udvalgte boligprojekter, se forventet afkast og send en interessetilkendegivelse.</Text>
              <View style={styles.actions}>
                <Pressable accessibilityRole="button" style={({ pressed }) => [styles.startButton, pressed && styles.pressed]} onPress={() => navigation.navigate('Map')}>
                  <Text style={styles.startText}>Start</Text><Text style={styles.arrow}>→</Text>
                </Pressable>
                <Pressable accessibilityRole="button" accessibilityState={{ expanded: showMore }} onPress={() => setShowMore(!showMore)} style={styles.learnLink}>
                  <Text style={styles.learnText}>{showMore ? 'Vis mindre' : 'Læs mere'}</Text><Text style={styles.learnArrow}>{showMore ? '−' : '↗'}</Text>
                </Pressable>
              </View>
              {showMore && <Text style={styles.learnDescription}>PropertyScout samler udvalgte boligprojekter ét sted, så du kan udforske muligheder og række ud, når noget vækker din interesse.</Text>}
            </View>
            <ArchitectureIllustration wide={width >= 760} />
          </View>

          <View style={styles.previewSection}>
            <View style={[styles.sectionHeading, compact && styles.compactSectionHeading]}><Text style={styles.sectionEyebrow}>ET UDVALG AF MULIGHEDER</Text><Text style={styles.sectionNote}>Et kig ind i PropertyScout</Text></View>
            <Pressable
              accessibilityRole="button"
              accessibilityLabel={property?.navn ? `Se ${property.navn}` : 'Se udvalgt boligprojekt'}
              accessibilityState={{ disabled: !canOpenProperty }}
              disabled={!canOpenProperty}
              onPress={() => navigation.navigate('PropertyDetails', { ejendom_id: property.id })}
              style={({ pressed }) => [styles.propertyCard, pressed && canOpenProperty && styles.propertyCardPressed]}
            >
              <View style={styles.cardIcon}><View style={styles.cardRoof} /><View style={styles.cardBuilding}><View style={styles.cardWindow} /><View style={styles.cardWindow} /><View style={styles.cardWindow} /><View style={styles.cardWindow} /></View></View>
              <View style={styles.propertyInfo}>
                {loading ? (
                  <View style={styles.loadingRow}><ActivityIndicator size="small" color={colors.teal} /><Text style={styles.stateText}>Henter boligprojekt…</Text></View>
                ) : error ? (
                  <View><Text style={styles.propertyName}>Boligprojekter</Text><Text style={styles.stateText}>Forhåndsvisningen kunne ikke hentes lige nu.</Text><Pressable onPress={loadProperty}><Text style={styles.retry}>Prøv igen</Text></Pressable></View>
                ) : property ? (
                  <><Text numberOfLines={1} style={styles.propertyName}>{property.navn || 'Udvalgt boligprojekt'}</Text><Text numberOfLines={1} style={styles.propertyAddress}>{property.adresse || 'Se projektets beliggenhed på kortet'}</Text><View style={styles.metrics}><View><Text style={styles.metricLabel}>PROJEKTETS VÆRDI</Text><Text style={styles.metricValue}>{formatDkk(property.investeringsbeloeb_dkk)}</Text></View><View style={styles.metricDivider} /><View><Text style={styles.metricLabel}>FORVENTET AFKAST</Text><Text style={styles.metricValue}>{range}</Text></View></View></>
                ) : (
                  <><Text style={styles.propertyName}>Dit næste boligprojekt</Text><Text style={styles.stateText}>Udforsk udvalgte projekter på kortet.</Text></>
                )}
              </View>
              <View style={styles.cardBadge}><Text style={styles.badgeText}>UDVALGT</Text></View>
              {canOpenProperty && <Text accessibilityElementsHidden style={styles.cardChevron}>›</Text>}
            </Pressable>
            <Text style={styles.disclaimer}>Alle investeringsbeløb og afkast er vejledende, simulerede estimater. Afkast er ikke garanteret.</Text>
          </View>
          <View style={styles.footer}><View style={styles.footerRule} /><Text style={styles.footerText}>GODE BOLIGER. KLARERE OVERBLIK.</Text><View style={styles.footerRule} /></View>
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1, backgroundColor: colors.paper },
  scrollContent: { flexGrow: 1, paddingHorizontal: 26, paddingBottom: 22 },
  compactContent: { paddingHorizontal: 20 },
  content: { width: '100%', maxWidth: 1120, alignSelf: 'center' },
  wideContent: { paddingHorizontal: 28 },
  header: { height: 66, flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', borderBottomWidth: 1, borderColor: colors.line },
  brand: { flexDirection: 'row', alignItems: 'center', gap: 10 },
  brandIcon: { width: 30, height: 30, justifyContent: 'flex-end', alignItems: 'center' },
  brandRoof: { width: 22, height: 22, borderLeftWidth: 2, borderTopWidth: 2, borderColor: colors.teal, transform: [{ rotate: '45deg' }], position: 'absolute', top: 0, left: 4 },
  brandBuilding: { width: 22, height: 20, borderWidth: 1.5, borderColor: colors.navy, backgroundColor: colors.paper, flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'center', alignContent: 'center', gap: 3 },
  brandWindow: { width: 4, height: 5, backgroundColor: colors.teal },
  brandName: { color: colors.navy, fontSize: 17, fontWeight: '700', letterSpacing: -0.5 },
  headerLabel: { color: colors.muted, fontSize: 11, letterSpacing: 1.5, fontWeight: '600' },
  hero: { paddingTop: 32, paddingBottom: 26 },
  wideHero: { flexDirection: 'row', alignItems: 'center', gap: 48, paddingTop: 42, paddingBottom: 36 },
  heroCopy: { flex: 1 },
  eyebrow: { flexDirection: 'row', alignItems: 'center', gap: 8, marginBottom: 15 },
  eyebrowDot: { width: 7, height: 7, borderRadius: 4, backgroundColor: colors.teal },
  eyebrowText: { color: '#426E69', fontSize: 11, letterSpacing: 1.2, fontWeight: '700' },
  headline: { color: colors.navy, fontSize: 43, lineHeight: 52, letterSpacing: -1.5, fontWeight: '500', maxWidth: 500 },
  compactHeadline: { fontSize: 36, lineHeight: 44 },
  subtitle: { color: '#40545C', fontSize: 16, lineHeight: 26, marginTop: 13, maxWidth: 440 },
  actions: { flexDirection: 'row', alignItems: 'center', gap: 25, marginTop: 23 },
  startButton: { backgroundColor: colors.navy, minWidth: 146, height: 52, borderRadius: 9, paddingHorizontal: 20, flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  pressed: { opacity: 0.84 },
  startText: { color: colors.white, fontWeight: '600', fontSize: 15 },
  arrow: { color: colors.white, fontSize: 21, marginLeft: 22 },
  learnLink: { flexDirection: 'row', alignItems: 'center', gap: 7, paddingVertical: 12 },
  learnText: { color: colors.navy, fontSize: 14, fontWeight: '600' },
  learnArrow: { color: colors.teal, fontSize: 17 },
  learnDescription: { marginTop: 12, maxWidth: 430, color: '#4D6067', fontSize: 14, lineHeight: 22 },
  artwork: { height: 220, marginTop: 24, overflow: 'hidden', borderRadius: 12, position: 'relative' },
  wideArtwork: { width: '46%', height: 250, marginTop: 0 },
  artworkImage: { width: '100%', height: '100%', borderRadius: 12 },
  artCaption: { position: 'absolute', bottom: 14, left: 16 },
  artCaptionText: { color: '#263F3B', fontSize: 13, lineHeight: 18, letterSpacing: 0.8, fontWeight: '700' },
  previewSection: { marginTop: 2 },
  sectionHeading: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'baseline', marginBottom: 11 },
  compactSectionHeading: { flexDirection: 'column', alignItems: 'flex-start', gap: 4 },
  sectionEyebrow: { color: '#426E69', fontSize: 11, letterSpacing: 1.1, fontWeight: '700' },
  sectionNote: { color: colors.muted, fontSize: 13 },
  propertyCard: { minHeight: 112, padding: 14, backgroundColor: colors.white, borderWidth: 1, borderColor: '#ECE9E2', borderRadius: 11, flexDirection: 'row', alignItems: 'center', gap: 14, shadowColor: '#1E3034', shadowOpacity: 0.045, shadowRadius: 10, shadowOffset: { width: 0, height: 3 }, elevation: 1 },
  propertyCardPressed: { opacity: 0.9, backgroundColor: '#FBFAF7' },
  cardChevron: { color: '#78908C', fontSize: 24, lineHeight: 28, marginLeft: -8 },
  cardIcon: { width: 58, height: 68, backgroundColor: '#E9EEE8', borderRadius: 7, justifyContent: 'flex-end', alignItems: 'center', paddingBottom: 10, overflow: 'hidden' },
  cardRoof: { width: 32, height: 32, borderLeftWidth: 4, borderTopWidth: 4, borderColor: colors.teal, transform: [{ rotate: '45deg' }], position: 'absolute', top: 10, left: 14 },
  cardBuilding: { width: 33, height: 30, borderWidth: 1, borderColor: colors.navy, backgroundColor: '#F7F5F0', flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'center', alignContent: 'center', gap: 4 },
  cardWindow: { width: 6, height: 6, backgroundColor: colors.teal },
  propertyInfo: { flex: 1, minWidth: 0, justifyContent: 'center' },
  propertyName: { color: colors.navy, fontSize: 14, fontWeight: '700' },
  propertyAddress: { color: colors.muted, fontSize: 12, lineHeight: 17, marginTop: 3 },
  metrics: { flexDirection: 'row', alignItems: 'center', marginTop: 12, gap: 13 },
  metricLabel: { color: '#59686D', fontSize: 9, letterSpacing: 0.5, fontWeight: '700' },
  metricValue: { color: colors.navy, fontSize: 13, fontWeight: '700', marginTop: 3 },
  metricDivider: { height: 27, width: 1, backgroundColor: colors.line },
  cardBadge: { alignSelf: 'flex-start', borderRadius: 4, paddingHorizontal: 6, paddingVertical: 4, backgroundColor: '#EDF2EE' },
  badgeText: { color: '#426E69', fontSize: 9, letterSpacing: 0.5, fontWeight: '700' },
  loadingRow: { flexDirection: 'row', gap: 9, alignItems: 'center' },
  stateText: { color: colors.muted, fontSize: 13, marginTop: 3, lineHeight: 19 },
  retry: { color: '#426E69', fontSize: 13, fontWeight: '700', marginTop: 5 },
  disclaimer: { color: '#59635F', fontSize: 12, lineHeight: 18, marginTop: 9 },
  footer: { marginTop: 20, flexDirection: 'row', gap: 12, alignItems: 'center', justifyContent: 'center' },
  footerRule: { height: 1, width: 28, backgroundColor: colors.line },
  footerText: { color: '#626D68', fontSize: 10, letterSpacing: 1.1, fontWeight: '600' },
});
