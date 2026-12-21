# Laser Studio Compagnon RPM package (Fedora, EPEL 10). See packaging/compagnon/README.md.
#
# Built on Copr by `make -f .copr/Makefile srpm spec=packaging/compagnon/laser-studio-compagnon.spec`:
# the archive is the git repository at the built commit. On a v* release tag of Laser Studio, the package
# is the released version; elsewhere the Makefile defines `commit`, `snapdate` and `commitcount`
# (Version <base_version>^YYYYMMDD.<commit count>git<commit>).
#
# APIFlask and three of its dependencies are in neither Fedora nor EPEL: their wheels from PyPI are bundled
# in the private module directory, checked against their SHA-256 in %%prep.

%global forgeurl https://github.com/Jgood3d/laser-studio-pro
# Must equal __version__ in src/laser_compagnon/__init__.py (checked in %%check).
%global base_version 1.0.0
%global libdir %{_prefix}/lib/laser-compagnon

%global apiflask_version 3.1.3
%global apispec_version 6.10.1
# 1.3.0: the last one working with marshmallow 3 (Fedora and EPEL 10 ship 3.25).
%global flask_marshmallow_version 1.3.0
%global webargs_version 8.7.1

%if %{defined commit}
%global shortcommit %(c=%{commit}; echo ${c:0:7})
%global snapinfo ^%{snapdate}.%{commitcount}git%{shortcommit}
%endif

Name:           laser-studio-compagnon
Version:        %{base_version}%{?snapinfo}
Release:        1%{?dist}
Summary:        HTTPS companion that drives GRBL laser engravers for Laser Studio Pro

# Code: GPL-3.0-or-later. Bundled APIFlask: MIT AND BSD-3-Clause (portions from Flask); apispec, webargs,
# flask-marshmallow: MIT.
License:        GPL-3.0-or-later AND MIT AND BSD-3-Clause
URL:            %{forgeurl}
# Made by .copr/Makefile from the git repository (git archive).
Source0:        %{name}-%{base_version}.tar.gz
Source1:        https://files.pythonhosted.org/packages/py3/a/apiflask/apiflask-%{apiflask_version}-py3-none-any.whl
Source2:        https://files.pythonhosted.org/packages/py3/a/apispec/apispec-%{apispec_version}-py3-none-any.whl
Source3:        https://files.pythonhosted.org/packages/py3/f/flask_marshmallow/flask_marshmallow-%{flask_marshmallow_version}-py3-none-any.whl
Source4:        https://files.pythonhosted.org/packages/py3/w/webargs/webargs-%{webargs_version}-py3-none-any.whl

BuildArch:      noarch

BuildRequires:  python3-devel
BuildRequires:  systemd-rpm-macros
# Import check of the whole service in %%check.
BuildRequires:  python3dist(flask) >= 2.2
BuildRequires:  python3dist(flask-httpauth) >= 4.8
BuildRequires:  python3dist(marshmallow) >= 3.20
BuildRequires:  python3dist(packaging)
BuildRequires:  python3dist(pydantic) >= 2
BuildRequires:  python3dist(email-validator)
BuildRequires:  python3dist(cryptography) >= 38
BuildRequires:  python3dist(zeroconf) >= 0.47
BuildRequires:  python3dist(ifaddr)
BuildRequires:  python3dist(pyserial)
BuildRequires:  python3dist(pyyaml)
BuildRequires:  python3dist(numpy)
BuildRequires:  python3dist(gunicorn) >= 23

# Written by hand: the modules are in a private directory, out of reach of the Python dependency generator.
Requires:       python3 >= 3.11
Requires:       python3dist(flask) >= 2.2
Requires:       python3dist(flask-httpauth) >= 4.8
Requires:       python3dist(marshmallow) >= 3.20
Requires:       python3dist(packaging)
Requires:       python3dist(pydantic) >= 2
Requires:       python3dist(email-validator)
Requires:       python3dist(cryptography) >= 38
Requires:       python3dist(zeroconf) >= 0.47
Requires:       python3dist(ifaddr)
Requires:       python3dist(pyserial)
Requires:       python3dist(pyyaml)
Requires:       python3dist(numpy)
Requires:       python3dist(gunicorn) >= 23
# runuser: the launcher run by root (pair, %%post) switches to the service user.
Requires:       util-linux
Requires(post): util-linux
%if 0%{?rhel}
# rpm 4.19 of EL 10 creates the sysusers.d user only at the end of the transaction (systemd file trigger):
# too late for the owner of the data directories and for the certificate made in %%post. Made in %%pre.
Requires(pre):  shadow-utils
%endif
# mDNS announcement (Laser Studio finds the companion), sleep inhibition during a job.
Recommends:     avahi
Recommends:     polkit
# Cameras. Suggests rather than Recommends: Fedora's python3-opencv pulls VTK and Qt (about 600 packages).
Suggests:       python3-opencv

# shortcut: bundled while Fedora and EPEL lack them; drop each one when it gets packaged.
Provides:       bundled(python3dist(apiflask)) = %{apiflask_version}
Provides:       bundled(python3dist(apispec)) = %{apispec_version}
Provides:       bundled(python3dist(flask-marshmallow)) = %{flask_marshmallow_version}
Provides:       bundled(python3dist(webargs)) = %{webargs_version}

%description
Laser Studio Compagnon runs on a small computer (Raspberry Pi, PC) plugged into
one or more GRBL laser engravers and cameras over USB. Laser Studio Pro finds it
on the local network (mDNS), pairs with it, and sends G-code to its HTTPS REST
API (versioned, documented with Swagger); the companion stores the files and
engraves them itself, so the workstation does not have to stay connected.

HTTPS and a per-client token are always required. The service runs as the
unprivileged laser-compagnon user.


%prep
%autosetup -n %{name}-%{base_version}
cat > wheels.sha256 <<EOF
3bb9beec17feefc2e4f8ac296fffd08612584a7709aafa831354bbdaed3202e0  %{SOURCE1}
3fd9a4b624dfabf3a9d25610c0fcb743ac8e66495037d914ee3977ec4bf0386b  %{SOURCE2}
c0a0644b46406851873ab41c1e8a7de3ef27fa69b00b89bf630f1696ec0813a0  %{SOURCE3}
a184aed9d2509e6e14ab99ee3e9dc3a614c7070affe94cd4dfdb0d002e0a6e5f  %{SOURCE4}
EOF
sha256sum -c wheels.sha256
mkdir vendor licenses
for whl in %{SOURCE1} %{SOURCE2} %{SOURCE3} %{SOURCE4}; do
    %{python3} -m zipfile -e "$whl" vendor/
done
# Licenses of the bundled libraries, under distinct names (several are called LICENSE).
for f in vendor/*.dist-info/LICENSE vendor/*.dist-info/licenses/*; do
    dist=${f#vendor/}; dist=${dist%%%%.dist-info/*}
    cp -p "$f" "licenses/$dist-$(basename "$f")"
done


%build
# Pure Python, nothing to build: the modules are copied as they are.


%install
install -d %{buildroot}%{libdir}
cp -pr src/laser_common src/laser_compagnon vendor/* %{buildroot}%{libdir}/
find %{buildroot}%{libdir} -name __pycache__ -prune -exec rm -rf {} +
# Licenses: in %%license only (the dist-info folders stay, webargs reads its version there).
rm -r %{buildroot}%{libdir}/*.dist-info/licenses %{buildroot}%{libdir}/flask_marshmallow-*.dist-info/LICENSE
# rpm clamps file times to SOURCE_DATE_EPOCH after %%install: done before compiling, so the .pyc match.
if [ -n "${SOURCE_DATE_EPOCH:-}" ]; then
    find %{buildroot}%{libdir} -newermt "@$SOURCE_DATE_EPOCH" -exec touch -h -d "@$SOURCE_DATE_EPOCH" {} +
fi
%py_byte_compile %{python3} %{buildroot}%{libdir}

install -Dpm 0755 packaging/compagnon/laser-compagnon %{buildroot}%{_bindir}/laser-compagnon
install -Dpm 0644 packaging/compagnon/debian/laser-studio-compagnon.service \
    %{buildroot}%{_unitdir}/laser-studio-compagnon.service
install -Dpm 0644 packaging/compagnon/laser-compagnon.sysusers %{buildroot}%{_sysusersdir}/laser-compagnon.conf
install -Dpm 0644 packaging/compagnon/config.toml %{buildroot}%{_sysconfdir}/laser-compagnon/config.toml
install -Dpm 0644 packaging/compagnon/50-laser-studio-compagnon.rules \
    %{buildroot}%{_datadir}/polkit-1/rules.d/50-laser-studio-compagnon.rules
install -d %{buildroot}%{_sharedstatedir}/laser-compagnon %{buildroot}%{_sysconfdir}/laser-compagnon/tls


%check
test "$(sed -n 's/^__version__ = "\(.*\)"/\1/p' src/laser_compagnon/__init__.py)" = "%{base_version}"
# Every module of the service, with the dependencies required above.
cd %{buildroot}%{libdir}
# __main__ would start the command line.
for m in $(find laser_compagnon -name '*.py' ! -name __main__.py | sed 's/\.py$//; s|/|.|g; s/\.__init__$//'); do
    PYTHONPATH=. %{python3} -c "import $m" || exit 1
done


%pre
%if 0%{?rhel}
getent group laser-compagnon >/dev/null || groupadd -r laser-compagnon
getent passwd laser-compagnon >/dev/null || useradd -r -g laser-compagnon -d %{_sharedstatedir}/laser-compagnon \
    -s /usr/sbin/nologin -c "Laser Studio Compagnon" laser-compagnon
%endif
# Upgrade refused during a job: stopping the service would stop the job (laser off) in the middle of the
# piece. A running job keeps its resume point in jobs/running/ (written every 2 s, removed at the end).
# LASER_COMPAGNON_FORCE=1 overrides.
if [ "$1" -gt 1 ] && [ "${LASER_COMPAGNON_FORCE:-0}" != "1" ]; then
    for point in %{_sharedstatedir}/laser-compagnon/jobs/running/*.json; do
        if [ -e "$point" ]; then
            echo "Laser Studio Compagnon: a job is running, upgrade refused." >&2
            echo "Wait for the end of the job (or cancel it), then upgrade again." >&2
            echo "To override: sudo LASER_COMPAGNON_FORCE=1 dnf upgrade" >&2
            exit 1
        fi
    done
fi

%post
%systemd_post laser-studio-compagnon.service
if [ "$1" -eq 1 ]; then
    # Certificate made now (as the service user, by the launcher): its fingerprint is shown at install.
    sha256=$(%{_bindir}/laser-compagnon fingerprint 2>/dev/null | tail -n 1) || :
    cat <<EOF

Laser Studio Compagnon: HTTPS service on port 8443 (settings: /etc/laser-compagnon/config.toml).
Start it: sudo systemctl enable --now laser-studio-compagnon
Open the firewall: sudo firewall-cmd --permanent --add-port=8443/tcp --add-service=mdns && sudo firewall-cmd --reload
Certificate fingerprint (SHA-256), to compare in Laser Studio:
  $sha256
Pair Laser Studio: sudo laser-compagnon pair --admin
Web page (https://<this machine>:8443/): set its password with sudo laser-compagnon set-password

EOF
fi

%preun
%systemd_preun laser-studio-compagnon.service

%postun
%systemd_postun_with_restart laser-studio-compagnon.service


%files
%license LICENSE licenses/*
%doc packaging/compagnon/README.md
%{_bindir}/laser-compagnon
%{libdir}/
%{_unitdir}/laser-studio-compagnon.service
%{_sysusersdir}/laser-compagnon.conf
%dir %{_sysconfdir}/laser-compagnon
%config(noreplace) %{_sysconfdir}/laser-compagnon/config.toml
%dir %attr(0700,laser-compagnon,laser-compagnon) %{_sysconfdir}/laser-compagnon/tls
%dir %attr(0700,laser-compagnon,laser-compagnon) %{_sharedstatedir}/laser-compagnon
%{_datadir}/polkit-1/rules.d/50-laser-studio-compagnon.rules


%changelog
* Mon Dec 21 2026 Antoine Le Morvan <antoine@le-morvan.com> - 1.0.0-1
- Version 1.0.0, released with Laser Studio Pro 3.0.6

* Sun Dec 06 2026 Antoine Le Morvan <antoine@le-morvan.com> - 0.1.0-1
- Initial package
