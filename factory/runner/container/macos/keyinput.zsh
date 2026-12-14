# acquire_key <file>: read the OpenAI API key with a hidden prompt and store it in <file> (mode 600).
# The key is never printed, logged, passed in argv or exported. On rejection only the length and character-class counts are shown.
acquire_key() {
  local file=$1 k bad ctl
  print -n $'\e[?2004l'                       # a pasted key must not arrive wrapped in bracketed-paste markers
  read -rs "?OpenAI API key for the proxy (hidden): " k; print
  k=${k//$'\e[200~'/}; k=${k//$'\e[201~'/}; k=${k//$'\r'/}    # remove terminal paste markers and carriage returns
  k=${${k##[[:space:]]#}%%[[:space:]]#}                        # trim surrounding whitespace
  if [[ ! "$k" =~ '^sk-[A-Za-z0-9_-]{17,}$' ]]; then          # sk-, sk-proj-, sk-svcacct-, ... (url-safe characters, >= 20 total)
    bad=${k//[A-Za-z0-9_-]/}; ctl=${bad//[[:print:]]/}
    print -u2 "ERROR: that does not look like an OpenAI key; nothing was saved."
    print -u2 "       length=${#k}, starts with 'sk-': $([[ $k == sk-* ]] && print yes || print no), characters outside [A-Za-z0-9_-]: ${#bad} (control characters: ${#ctl})"
    k=; return 1
  fi
  ( umask 077; print -rn -- "$k" > "$file" ) || { k=; return 1; }
  chmod 600 "$file"; k=
  [[ "$(stat -f %Lp "$file")" == 600 ]] || { print -u2 "ERROR: key file permissions"; return 1; }
}
