{
  projectRootFile = "flake.nix";

  settings.global.excludes = [
    ".copier-answers*.yml"
    ".venv/**"
    "flake.lock"
    "uv.lock"
    "lefthook.yml"
    "scripts/new-worktree.sh"
    "scripts/verify.sh"
    "*.sarif"
    "*.cdx.json"
  ];

  programs = {
    nixfmt = {
      enable = true;
      strict = true;
    };

    shfmt = {
      enable = true;
      indent_size = 2;
      simplify = true;
    };

    ruff-format.enable = true;

    taplo.enable = true;
  };
}
