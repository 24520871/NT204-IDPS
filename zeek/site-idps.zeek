##! NT204 Lab - Zeek Signature & Intel loader
##! Copy signatures/*.sig and intel/*.intel into $ZEEK_HOME/share/zeek/site/
##! and @load this file from $ZEEK_HOME/share/zeek/site/local.zeek.

@load base/frameworks/cluster
@load base/frameworks/logging

# --- Vung noi bo (cho Site::local_nets: known-hosts, detect-external-names...) ---
redef Site::local_nets += { 10.0.1.0/24, 10.0.2.0/24, 10.0.9.0/24 };

# --- Gan ten sensor (worker-ext/worker-dmz/worker-lan) vao MOI log ---
# Ba worker cung ghi vao spool/logger; truong `idps_sensor` cho phep Splunk (VM5) dinh tuyen
# log ve index zeek_ext / zeek_dmz / zeek_lan (xem splunk/apps/idps_lab/default/transforms.conf).
module IDPS;

type Extension: record {
    sensor: string &log;
};

function add_extension(path: string): Extension
    {
    return Extension($sensor=(Cluster::node != "" ? Cluster::node : "standalone"));
    }

redef Log::default_ext_func = add_extension;
redef Log::default_ext_prefix = "idps_";

module GLOBAL;

@load policy/frameworks/intel/seen
@load policy/frameworks/intel/do_notice
@load frameworks/files/hash-all-files

@load-sigs ./signatures/tool-ua.sig
@load-sigs ./signatures/webapp-exploit.sig

redef Intel::read_files += {
    fmt("%s/intel/lab-iocs.intel", @DIR),
};
