import { useState } from 'react';
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { submitInterest } from '../services/interests';
import { validateOptionalPhone } from '../utils/phoneField';

const colors = { paper: '#F7F5F0', navy: '#102D42', teal: '#527F7B', muted: '#586970', line: '#E4E0D7', white: '#FFFFFF' };

export default function ContactScreen({ route }) {
  const { ejendom_id } = route.params;
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [phone, setPhone] = useState('');
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const [success, setSuccess] = useState(false);

  async function onSubmit() {
    setMessage('');
    const phoneResult = validateOptionalPhone(phone);
    if (!phoneResult.ok) {
      setMessage(phoneResult.error);
      return;
    }

    setBusy(true);
    try {
      await submitInterest({ ejendom_id, navn: name, email, telefon: phoneResult.value });
      setSuccess(true);
    } catch (error) {
      setMessage(error?.message || 'Vi kunne ikke sende din interesse. Prøv igen om lidt.');
    } finally { setBusy(false); }
  }

  return (
    <SafeAreaView style={styles.safe} edges={['bottom']}>
      <ScrollView contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
        <View style={styles.brand}><View style={styles.brandIcon}><View style={styles.roof} /><View style={styles.building}><View style={styles.window} /><View style={styles.window} /><View style={styles.window} /><View style={styles.window} /></View></View><Text style={styles.brandName}>PropertyScout</Text></View>
        {success ? <View style={styles.card}><Text style={styles.title}>Tak for din interesse!</Text><Text style={styles.body}>Din interessetilkendegivelse er modtaget. Vi kontakter dig snarest.</Text></View> : <View style={styles.card}>
          <Text style={styles.eyebrow}>INTERESSETILKENDEGIVELSE</Text>
          <Text style={styles.title}>Vis din interesse</Text>
          <Text style={styles.body}>Udfyld dine kontaktoplysninger, så vender vi tilbage om boligprojektet.</Text>
          <Text style={styles.label}>Navn</Text><TextInput value={name} onChangeText={setName} placeholder="Dit fulde navn" autoCapitalize="words" style={styles.input} accessibilityLabel="Navn" />
          <Text style={styles.label}>E-mail</Text><TextInput value={email} onChangeText={setEmail} placeholder="navn@eksempel.dk" keyboardType="email-address" autoCapitalize="none" autoCorrect={false} style={styles.input} accessibilityLabel="E-mail" />
          <Text style={styles.label}>Telefon (valgfrit)</Text><TextInput value={phone} onChangeText={setPhone} placeholder="Telefonnummer" keyboardType="phone-pad" style={styles.input} accessibilityLabel="Telefon" />
          {message ? <Text accessibilityRole="alert" style={styles.error}>{message}</Text> : null}
          <Pressable accessibilityRole="button" disabled={busy} onPress={onSubmit} style={({ pressed }) => [styles.button, pressed && styles.pressed, busy && styles.disabled]}>
            {busy ? <ActivityIndicator color={colors.white} /> : <Text style={styles.buttonText}>Send interesse</Text>}
          </Pressable>
          <Text style={styles.disclaimer}>Din henvendelse er helt uforpligtende.</Text>
        </View>}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({ safe: { flex: 1, backgroundColor: colors.paper }, content: { flexGrow: 1, width: '100%', maxWidth: 620, alignSelf: 'center', padding: 24, justifyContent: 'center' }, brand: { flexDirection: 'row', alignItems: 'center', gap: 10, marginBottom: 24 }, brandIcon: { width: 30, height: 30, justifyContent: 'flex-end', alignItems: 'center' }, roof: { width: 22, height: 22, borderLeftWidth: 2, borderTopWidth: 2, borderColor: colors.teal, transform: [{ rotate: '45deg' }], position: 'absolute', top: 0, left: 4 }, building: { width: 22, height: 20, borderWidth: 1.5, borderColor: colors.navy, backgroundColor: colors.paper, flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'center', alignContent: 'center', gap: 3 }, window: { width: 4, height: 5, backgroundColor: colors.teal }, brandName: { color: colors.navy, fontSize: 17, fontWeight: '700', letterSpacing: -0.5 }, card: { backgroundColor: colors.white, borderWidth: 1, borderColor: '#ECE9E2', borderRadius: 12, padding: 24 }, eyebrow: { color: '#426E69', fontSize: 11, letterSpacing: 1.1, fontWeight: '700' }, title: { color: colors.navy, fontSize: 29, lineHeight: 36, fontWeight: '600', marginTop: 10 }, body: { color: '#40545C', fontSize: 15, lineHeight: 23, marginTop: 8, marginBottom: 20 }, label: { color: colors.navy, fontSize: 13, fontWeight: '600', marginTop: 14, marginBottom: 7 }, input: { height: 48, borderWidth: 1, borderColor: colors.line, borderRadius: 8, paddingHorizontal: 13, color: colors.navy, backgroundColor: '#FFFEFC', fontSize: 15 }, button: { minHeight: 50, backgroundColor: colors.navy, borderRadius: 8, alignItems: 'center', justifyContent: 'center', marginTop: 22 }, buttonText: { color: colors.white, fontSize: 15, fontWeight: '600' }, pressed: { opacity: 0.85 }, disabled: { opacity: 0.7 }, error: { color: '#A3332E', fontSize: 13, lineHeight: 19, marginTop: 12 }, disclaimer: { color: colors.muted, fontSize: 12, textAlign: 'center', marginTop: 14 } });
