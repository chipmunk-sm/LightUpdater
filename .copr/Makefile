.RECIPEPREFIX = >
.ONESHELL:
SHELL = /bin/bash
.SHELLFLAGS = -euo pipefail -c

top := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/..)
specfile := $(top)/rpm/lightupdater.spec
outdir ?= $(top)/out/srpm

.PHONY: srpm
srpm:
> for tool in rpmbuild git tar gzip; do
>   command -v "$$tool" > /dev/null || { dnf -y install rpm-build git-core tar gzip; break; }
> done
> version=$$(sed -n 's/^Version: *//p' "$(specfile)")
> work=$$(mktemp -d)
> trap 'rm -rf "$$work"' EXIT
> git config --global --add safe.directory "$(top)"
> mkdir -p "$$work/lightupdater-$$version" "$(outdir)"
> git -C "$(top)" archive --format=tar HEAD | tar -C "$$work/lightupdater-$$version" -xf -
> tar -C "$$work" -czf "$$work/lightupdater-$$version.tar.gz" "lightupdater-$$version"
> cp "$(specfile)" "$$work/lightupdater.spec"
> if [ "$$(git -C "$(top)" tag --points-at HEAD --list "v$$version")" != "v$$version" ]; then
>   snapshot="0.$$(git -C "$(top)" log -1 --format=%cd --date=format:%Y%m%d%H%M%S HEAD).git$$(git -C "$(top)" rev-parse --short=7 HEAD)"
>   sed -i "s/^Release:.*/Release:        $$snapshot%{?dist}/" "$$work/lightupdater.spec"
> fi
> rpmbuild -bs --define "_sourcedir $$work" --define "_srcrpmdir $(outdir)" "$$work/lightupdater.spec"
