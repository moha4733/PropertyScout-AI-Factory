const assert = require('node:assert/strict'); const {test} = require('node:test');
const React = require('react'); const TestRenderer = require('react-test-renderer'); const {act} = TestRenderer;
const mod = require('./out.cjs'); const Screen = mod.default;
const mock = require('./interests-mock.js'); const ERR = 'Telefonnummeret er ikke gyldigt. Brug 8 cifre, evt. med +45.';
async function mount() {
  mock.__state.calls.length = 0; mock.__state.failWith = null; let r;
  await act(async () => { r = TestRenderer.create(React.createElement(Screen, {route: {params: {ejendom_id: 'proj-1'}}})); });
  const by = label => r.root.findAll(n => n.type === 'TextInput' && n.props.accessibilityLabel === label)[0];
  const type = async (label, text) => { await act(async () => by(label).props.onChangeText(text)); };
  const submit = async () => { await act(async () => { await r.root.findAll(n => n.type === 'Pressable')[0].props.onPress(); }); };
  const texts = () => r.root.findAll(n => n.type === 'Text').map(n => [].concat(n.props.children).join(''));
  const alerts = () => r.root.findAll(n => n.type === 'Text' && n.props.accessibilityRole === 'alert').map(n => n.props.children);
  const cardChildren = () => { const card = r.root.findAll(n => n.type === 'View' && n.props.style && n.props.style.padding === 24)[0]; return React.Children.toArray(card.props.children).map(c => c.props && (c.props.accessibilityRole === 'alert' ? 'ALERT:' + c.props.children : (c.props.accessibilityLabel || c.props.accessibilityRole || c.props.children))); };
  return {r, type, submit, texts, alerts, cardChildren, by};
}
test('AC5: invalid phone does not call the service and shows the Danish error', async () => {
  for (const bad of ['12ab5678', '1234567', '123456789', '+46 12345678', 'abc']) {
    const ui = await mount(); await ui.type('Navn', 'Anna'); await ui.type('E-mail', 'a@example.dk'); await ui.type('Telefon', bad); await ui.submit();
    assert.equal(mock.__state.calls.length, 0, bad); assert.deepEqual(ui.alerts(), [ERR], bad);
    assert.equal(ui.by('Telefon').props.value, bad, 'input text is kept');
    assert.equal(ui.r.root.findAll(n => n.type === 'Pressable')[0].props.disabled, false, 'button not left busy');
  }
});
test('AC5: the error sits directly under the phone field (before the button)', async () => {
  const ui = await mount(); await ui.type('Telefon', '12ab'); await ui.submit(); const kids = ui.cardChildren();
  const phone = kids.indexOf('Telefon'); assert.ok(phone > 0);
  assert.equal(kids[phone + 1], 'ALERT:' + ERR, 'next sibling after the phone input is the error text');
  assert.equal(kids[phone + 2], 'button');
});
test('AC6: valid phone is submitted formatted; field names and name/e-mail unchanged', async () => {
  for (const good of ['+45 12 34 56 78', '0045 12345678', '12 34 56 78', ' 12-34.56 78 ']) {
    const ui = await mount(); await ui.type('Navn', 'Anna Hansen'); await ui.type('E-mail', 'anna@example.dk'); await ui.type('Telefon', good); await ui.submit();
    assert.deepEqual(mock.__state.calls, [{ejendom_id: 'proj-1', navn: 'Anna Hansen', email: 'anna@example.dk', telefon: '12 34 56 78'}], good);
    assert.deepEqual(ui.alerts(), []); assert.ok(ui.texts().includes('Tak for din interesse!'));
  }
});
test('AC6: empty or whitespace phone is submitted as an empty string', async () => {
  for (const empty of ['', '   ', '\t']) {
    const ui = await mount(); await ui.type('Navn', 'B'); await ui.type('Telefon', empty); await ui.submit();
    assert.equal(mock.__state.calls.length, 1); assert.strictEqual(mock.__state.calls[0].telefon, ''); assert.deepEqual(Object.keys(mock.__state.calls[0]), ['ejendom_id', 'navn', 'email', 'telefon']);
  }
});
test('error clears on the next submit, and a service error is still shown unchanged', async () => {
  const ui = await mount(); await ui.type('Telefon', 'x'); await ui.submit(); assert.deepEqual(ui.alerts(), [ERR]);
  await ui.type('Telefon', '12345678'); mock.__state.failWith = 'Serverfejl'; await ui.submit();
  assert.deepEqual(ui.alerts(), ['Serverfejl']); assert.equal(mock.__state.calls.length, 1);
});
test('name and e-mail are not validated or changed by this PR (empty values still submitted)', async () => {
  const ui = await mount(); await ui.submit(); assert.deepEqual(mock.__state.calls, [{ejendom_id: 'proj-1', navn: '', email: '', telefon: ''}]);
});
