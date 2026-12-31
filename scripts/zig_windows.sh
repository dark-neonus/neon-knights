#!/bin/bash
# Zig as the Windows linker (and, called through a link named *dlltool*, as dlltool) for rustc's x86_64-pc-windows-gnu.
here=$(dirname "$(readlink -f "$0")")
zig=$(echo "$(dirname "$(git -C "$here" rev-parse --path-format=absolute --git-common-dir)")"/tools/zig/zig-x86_64-linux-*/zig)
case ${0##*/} in *dlltool*) exec "$zig" dlltool "$@" ;; esac
args=()
for a in "$@"; do
	case $a in
		-Wl,*.def) args+=("${a#-Wl,}") ;;
		# GNU things that Zig's linker does not know or brings itself
		-lgcc_eh|-lgcc_s|-lgcc|-l:libpthread.a|-lmsvcrt|-lmingwex|-lmingw32|-nodefaultlibs|-fno-use-linker-plugin|-Wl,--disable-auto-image-base|-Wl,--high-entropy-va|-Wl,--dynamicbase|-Wl,--nxcompat|-Wl,--disable-runtime-pseudo-reloc) ;;
		*) args+=("$a") ;;
	esac
done
exec "$zig" cc -target x86_64-windows-gnu "${args[@]}" -lunwind
