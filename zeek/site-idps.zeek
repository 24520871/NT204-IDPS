##! NT204 Lab - Zeek Signature & Intel loader
##! Copy signatures/*.sig and intel/*.intel into $ZEEK_HOME/share/zeek/site/
##! and @load this file from $ZEEK_HOME/share/zeek/site/local.zeek.

@load policy/frameworks/intel/seen
@load policy/frameworks/intel/do_notice
@load frameworks/files/hash-all-files

@load-sigs ./signatures/tool-ua.sig
@load-sigs ./signatures/webapp-exploit.sig

redef Intel::read_files += {
    fmt("%s/intel/lab-iocs.intel", @DIR),
};
