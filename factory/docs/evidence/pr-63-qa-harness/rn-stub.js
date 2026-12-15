const React = require('react');
const host = name => ({children, ...props}) => React.createElement(name, props, children);
exports.View = host('View'); exports.Text = host('Text'); exports.TextInput = host('TextInput');
exports.ScrollView = host('ScrollView'); exports.Pressable = host('Pressable'); exports.ActivityIndicator = host('ActivityIndicator');
exports.StyleSheet = {create: styles => styles};
