{
  description = "CC-CEDICT cut to the words wordfreq knows, each entry with its Zipf frequency";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixpkgs-unstable";
    rust-overlay = {
      url = "github:oxalica/rust-overlay";
      inputs.nixpkgs.follows = "nixpkgs";
    };
    crane.url = "github:ipetkov/crane";
    treefmt-nix = {
      url = "github:numtide/treefmt-nix";
      inputs.nixpkgs.follows = "nixpkgs";
    };
    pyproject-nix = {
      url = "github:pyproject-nix/pyproject.nix";
      inputs.nixpkgs.follows = "nixpkgs";
    };
    uv2nix = {
      url = "github:pyproject-nix/uv2nix";
      inputs = {
        pyproject-nix.follows = "pyproject-nix";
        nixpkgs.follows = "nixpkgs";
      };
    };
    pyproject-build-systems = {
      url = "github:pyproject-nix/build-system-pkgs";
      inputs = {
        pyproject-nix.follows = "pyproject-nix";
        uv2nix.follows = "uv2nix";
        nixpkgs.follows = "nixpkgs";
      };
    };
  };

  outputs =
    {
      self,
      nixpkgs,
      rust-overlay,
      crane,
      treefmt-nix,
      pyproject-nix,
      uv2nix,
      pyproject-build-systems,
    }:
    let
      inherit (nixpkgs) lib;
      forAllSystems =
        f:
        lib.genAttrs [ "x86_64-linux" "aarch64-linux" "aarch64-darwin" ] (
          system:
          f (
            import nixpkgs {
              inherit system;
              overlays = [ (import rust-overlay) ];
            }
          )
        );

      workspace = uv2nix.lib.workspace.loadWorkspace { workspaceRoot = ./builder; };
      overlay = workspace.mkPyprojectOverlay { sourcePreference = "wheel"; };
      pyprojectOverrides = final: prev: {
        jieba = prev.jieba.overrideAttrs (old: {
          nativeBuildInputs = old.nativeBuildInputs ++ final.resolveBuildSystem { setuptools = [ ]; };
        });
      };

      project =
        pkgs:
        let
          toolchain = pkgs.rust-bin.fromRustupToolchainFile ./rust-toolchain.toml;
          craneLib = (crane.mkLib pkgs).overrideToolchain (_: toolchain);
          cargo = {
            pname = "dict-cedict";
            version = "1.0.0";
            src = craneLib.cleanCargoSource ./.;
            strictDeps = true;
          };
          cargoArtifacts = craneLib.buildDepsOnly cargo;
          reader = craneLib.buildPackage (
            cargo
            // {
              inherit cargoArtifacts;
              cargoExtraArgs = "-p dict-cedict --example read";
              doCheck = false;
            }
          );
          pythonSet =
            (pkgs.callPackage pyproject-nix.build.packages { python = pkgs.python315; }).overrideScope
              (
                lib.composeManyExtensions [
                  pyproject-build-systems.overlays.default
                  overlay
                  pyprojectOverrides
                ]
              );
          venv = pythonSet.mkVirtualEnv "dict-cedict-builder" workspace.deps.default;
          source = lib.fileset.toSource {
            root = ./.;
            fileset = ./source/cedict_ts.u8;
          };
          dataset =
            pkgs.runCommand "dict-cedict"
              {
                meta = {
                  description = "CC-CEDICT cut to the words wordfreq knows, each entry with its Zipf frequency";
                  homepage = "https://github.com/shanzhu-lab/dict-cedict";
                  license = [ lib.licenses.cc-by-sa-40 ];
                };
              }
              ''
                ${venv}/bin/python -I ${./builder/build.py} \
                  --input ${source}/source/cedict_ts.u8 \
                  --licenses ${pkgs.spdx-license-list-data.text}/text \
                  --out $out
              '';
          treefmt = treefmt-nix.lib.evalModule pkgs {
            projectRootFile = "flake.nix";
            programs = {
              nixfmt.enable = true;
              taplo.enable = true;
              ruff-format.enable = true;
              rustfmt = {
                enable = true;
                package = toolchain;
                edition = "2024";
              };
              dprint = {
                enable = true;
                includes = [
                  "*.md"
                  "*.json"
                  "*.yaml"
                  "*.yml"
                ];
                settings = {
                  markdown.textWrap = "maintain";
                  plugins = pkgs.dprint-plugins.getPluginList (
                    plugins: with plugins; [
                      dprint-plugin-markdown
                      dprint-plugin-json
                      g-plane-pretty_yaml
                    ]
                  );
                };
              };
            };
            settings.formatter.dprint.options = [ "--no-gitignore" ];
            settings.global.excludes = [
              "LICENSES/*"
              "*/LICENSE-*"
              "builder/uv.lock"
              "source/*"
            ];
          };
        in
        {
          inherit
            toolchain
            craneLib
            cargo
            cargoArtifacts
            reader
            venv
            dataset
            treefmt
            ;
        };
    in
    {
      packages = forAllSystems (
        pkgs:
        let
          inherit (project pkgs) dataset;
        in
        {
          default = dataset;
          dict-cedict = dataset;
        }
      );

      checks = forAllSystems (
        pkgs:
        let
          p = project pkgs;
        in
        {
          package = p.dataset;
          tests = p.craneLib.cargoNextest (p.cargo // { inherit (p) cargoArtifacts; });
          read = pkgs.runCommand "dict-cedict-read" { } ''
            ${p.reader}/bin/read ${p.dataset}/dict-cedict.u8
            touch $out
          '';
          formatting = p.treefmt.config.build.check self;
        }
      );

      devShells = forAllSystems (
        pkgs:
        let
          p = project pkgs;
        in
        {
          default = pkgs.mkShell {
            packages = with pkgs; [
              p.toolchain
              p.treefmt.config.build.wrapper
              p.venv
              prek
              typos
              reuse
              statix
              deadnix
              actionlint
              zizmor
              cargo-deny
              cargo-nextest
              cargo-shear
              uv
              ruff
              ty
            ];
            env = {
              UV_PYTHON = "${p.venv}/bin/python";
              UV_PYTHON_DOWNLOADS = "never";
              UV_NO_SYNC = "1";
            };
          };
        }
      );

      formatter = forAllSystems (pkgs: (project pkgs).treefmt.config.build.wrapper);
    };
}
