{
  description = "Red-DiscordBot review cog dev environment";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs =
    { self, nixpkgs }:
    let
      systems = [ "x86_64-linux" "aarch64-linux" ];
      forAllSystems = f: nixpkgs.lib.genAttrs systems (system: f nixpkgs.legacyPackages.${system});
    in
    {
      devShells = forAllSystems (pkgs: {
        default = pkgs.mkShell {
          packages = [
            # Red 3.5.x requires Python >=3.8.1,<3.12 — 3.11 is the newest supported
            (pkgs.python311.withPackages (p: [ p.pip ]))
            pkgs.jdk17_headless # Audio cog (managed Lavalink) needs Java 17
            pkgs.git
          ];

          # manylinux wheels (orjson, etc.) dlopen libstdc++/libz at runtime
          LD_LIBRARY_PATH = pkgs.lib.makeLibraryPath [
            pkgs.stdenv.cc.cc.lib
            pkgs.zlib
          ];

          shellHook = ''
            if [ ! -d .venv ]; then
              python3.11 -m venv .venv
              .venv/bin/python -m pip install -U pip wheel
              .venv/bin/python -m pip install -U Red-DiscordBot pytest pytest-asyncio
            fi
            source .venv/bin/activate
          '';
        };
      });
    };
}
