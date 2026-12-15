import { useRef, useState } from 'react';
import {
  ScrollView,
  View,
  Text,
  Image,
  Pressable,
  StyleSheet,
} from 'react-native';

// Tekst og farver på mærkaten for hver fase.
const FASER = {
  foer: { label: 'Før', backgroundColor: '#444441', color: '#F1EFE8' },
  efter: { label: 'Efter', backgroundColor: '#0F6E56', color: '#E1F5EE' },
};

// Før-billeder først, så efter-billeder, så øvrige fotos.
const RAEKKEFOLGE = { foer: 0, efter: 1 };

function sorterFotos(fotos) {
  return [...fotos].sort(
    (a, b) => (RAEKKEFOLGE[a.fase] ?? 2) - (RAEKKEFOLGE[b.fase] ?? 2)
  );
}

export default function PhotoGallery({ photos, width, fallbackLabel }) {
  const scrollRef = useRef(null);
  const [index, setIndex] = useState(0);
  const [interacted, setInteracted] = useState(false);

  const fotos = sorterFotos(photos);
  const foerIndex = fotos.findIndex((f) => f.fase === 'foer');
  const efterIndex = fotos.findIndex((f) => f.fase === 'efter');
  const harFoerEfter = foerIndex !== -1 && efterIndex !== -1;

  function goTo(i) {
    scrollRef.current?.scrollTo({ x: i * width, animated: true });
    setIndex(i);
    setInteracted(true);
  }

  function onScrollEnd(event) {
    const i = Math.round(event.nativeEvent.contentOffset.x / width);
    if (i !== index) {
      setIndex(i);
      setInteracted(true);
    }
  }

  if (fotos.length === 0) {
    return (
      <View style={[styles.photo, styles.placeholder, { width }]}>
        <Text>Ingen billeder endnu</Text>
      </View>
    );
  }

  const aktivFase = fotos[index]?.fase;
  const naeste = fotos[index + 1];
  const hint =
    naeste?.fase === 'efter'
      ? 'Swipe for at se efter →'
      : 'Swipe for flere billeder →';

  return (
    <View style={styles.wrapper}>
      {harFoerEfter && (
        <View style={styles.segment} accessibilityRole="tablist">
          {[
            { fase: 'foer', i: foerIndex },
            { fase: 'efter', i: efterIndex },
          ].map(({ fase, i }) => {
            const aktiv = aktivFase === fase;
            return (
              <Pressable
                key={fase}
                onPress={() => goTo(i)}
                style={[styles.segmentItem, aktiv && styles.segmentItemActive]}
                accessibilityRole="tab"
                accessibilityState={{ selected: aktiv }}
              >
                <Text style={[styles.segmentText, aktiv && styles.segmentTextActive]}>
                  {FASER[fase].label}
                </Text>
              </Pressable>
            );
          })}
        </View>
      )}

      <ScrollView
        ref={scrollRef}
        horizontal
        pagingEnabled
        showsHorizontalScrollIndicator={false}
        onMomentumScrollEnd={onScrollEnd}
        style={{ width }}
      >
        {fotos.map((foto) => {
          const fase = FASER[foto.fase];
          return (
            <View key={foto.id} style={{ width }}>
              <Image
                source={{ uri: foto.url }}
                style={[styles.photo, { width }]}
                resizeMode="cover"
                accessibilityLabel={foto.alternativ_tekst || fallbackLabel}
              />
              {fase && (
                <Text
                  style={[
                    styles.badge,
                    { backgroundColor: fase.backgroundColor, color: fase.color },
                  ]}
                >
                  {fase.label}
                </Text>
              )}
            </View>
          );
        })}
      </ScrollView>

      {fotos.length > 1 && (
        <>
          <View style={styles.dots}>
            {fotos.map((foto, i) => (
              <Pressable
                key={foto.id}
                onPress={() => goTo(i)}
                hitSlop={8}
                accessibilityLabel={`Vis billede ${i + 1} af ${fotos.length}`}
              >
                <View style={[styles.dot, i === index && styles.dotActive]} />
              </Pressable>
            ))}
          </View>
          {!interacted && naeste && <Text style={styles.hint}>{hint}</Text>}
        </>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  wrapper: { marginBottom: 16 },
  photo: { height: 220, borderRadius: 8 },
  placeholder: {
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: '#eee',
    marginBottom: 16,
  },
  segment: {
    flexDirection: 'row',
    backgroundColor: '#eee',
    borderRadius: 8,
    padding: 3,
    marginBottom: 10,
  },
  segmentItem: {
    flex: 1,
    alignItems: 'center',
    paddingVertical: 7,
    borderRadius: 6,
  },
  segmentItemActive: { backgroundColor: '#fff' },
  segmentText: { fontSize: 14, color: '#666' },
  segmentTextActive: { color: '#000', fontWeight: '600' },
  badge: {
    position: 'absolute',
    top: 10,
    left: 10,
    paddingHorizontal: 10,
    paddingVertical: 3,
    borderRadius: 999,
    overflow: 'hidden',
    fontSize: 12,
    fontWeight: '600',
  },
  dots: {
    flexDirection: 'row',
    justifyContent: 'center',
    gap: 8,
    marginTop: 10,
  },
  dot: { width: 8, height: 8, borderRadius: 4, backgroundColor: '#ccc' },
  dotActive: { backgroundColor: '#222' },
  hint: { textAlign: 'center', fontSize: 12, color: '#666', marginTop: 6 },
});
