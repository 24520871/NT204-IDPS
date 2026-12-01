# Zeek signatures: Scanner & Attack Tool User-Agent detection
# Reference: Emerging Threats / Sigma HTTP User-Agent rules adapted for NT204 IDPS Lab
# Target: HTTP traffic to DMZ Web Server (10.0.1.10) and external services

signature idps-ua-nmap {
  ip-proto == tcp
  http-request-header /.*[Uu][Ss][Ee][Rr]-[Aa][Gg][Ee][Nn][Tt]:[^\r\n]*([Nn][Mm][Aa][Pp][[:space:]]+[Ss][Cc][Rr][Ii][Pp][Tt][Ii][Nn][Gg]|[Nn][Mm][Aa][Pp]).*/
  event "Scanner User-Agent detected: Nmap"
}

signature idps-ua-nikto {
  ip-proto == tcp
  http-request-header /.*[Uu][Ss][Ee][Rr]-[Aa][Gg][Ee][Nn][Tt]:[^\r\n]*[Nn][Ii][Kk][Tt][Oo].*/
  event "Scanner User-Agent detected: Nikto"
}

signature idps-ua-gobuster {
  ip-proto == tcp
  http-request-header /.*[Uu][Ss][Ee][Rr]-[Aa][Gg][Ee][Nn][Tt]:[^\r\n]*[Gg][Oo][Bb][Uu][Ss][Tt][Ee][Rr].*/
  event "Scanner User-Agent detected: Gobuster"
}

signature idps-ua-dirb {
  ip-proto == tcp
  http-request-header /.*[Uu][Ss][Ee][Rr]-[Aa][Gg][Ee][Nn][Tt]:[^\r\n]*([Dd][Ii][Rr][Bb][Uu][Ss][Tt][Ee][Rr]|[Dd][Ii][Rr][Bb]\/|[Mm][Oo][Zz][Ii][Ll][Ll][Aa]\/4\.0[[:space:]]*\([Cc][Oo][Mm][Pp][Aa][Tt][Ii][Bb][Ll][Ee];[[:space:]]*[Dd][Ii][Rr][Bb]).*/
  event "Scanner User-Agent detected: Dirb/DirBuster"
}

signature idps-ua-sqlmap {
  ip-proto == tcp
  http-request-header /.*[Uu][Ss][Ee][Rr]-[Aa][Gg][Ee][Nn][Tt]:[^\r\n]*[Ss][Qq][Ll][Mm][Aa][Pp].*/
  event "Attack Tool User-Agent detected: sqlmap"
}

signature idps-ua-hydra {
  ip-proto == tcp
  http-request-header /.*[Uu][Ss][Ee][Rr]-[Aa][Gg][Ee][Nn][Tt]:[^\r\n]*([Hh][Yy][Dd][Rr][Aa]|[Tt][Hh][Cc]-[Hh][Yy][Dd][Rr][Aa]).*/
  event "Brute Force Tool User-Agent detected: Hydra"
}

signature idps-ua-nuclei {
  ip-proto == tcp
  http-request-header /.*[Uu][Ss][Ee][Rr]-[Aa][Gg][Ee][Nn][Tt]:[^\r\n]*[Nn][Uu][Cc][Ll][Ee][Ii].*/
  event "Scanner User-Agent detected: Nuclei"
}

signature idps-ua-ffuf-wfuzz {
  ip-proto == tcp
  http-request-header /.*[Uu][Ss][Ee][Rr]-[Aa][Gg][Ee][Nn][Tt]:[^\r\n]*([Ff][Uu][Zz][Zz][[:space:]]+[Ff][Aa][Ss][Tt][Ee][Rr]|[Ff][Ff][Uu][Ff]|[Ww][Ff][Uu][Zz][Zz]).*/
  event "Fuzzer User-Agent detected: ffuf/wfuzz"
}

signature idps-ua-masscan {
  ip-proto == tcp
  http-request-header /.*[Uu][Ss][Ee][Rr]-[Aa][Gg][Ee][Nn][Tt]:[^\r\n]*[Mm][Aa][Ss][Ss][Cc][Aa][Nn].*/
  event "Scanner User-Agent detected: masscan"
}
