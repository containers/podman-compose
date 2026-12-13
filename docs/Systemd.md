# Starting a compose project with systemd

`podman-compose systemd` lets systemd start and stop a whole compose project.

It works with one shared systemd template unit, `podman-compose@.service`. Each project runs as
`podman-compose@<project>`.

## Usage

1. Install the template unit once, as a normal user:

   ```shell
   mkdir -p ~/.config/systemd/user
   podman-compose systemd -a create-unit > ~/.config/systemd/user/podman-compose@.service
   systemctl --user daemon-reload
   ```

   With write access to `/etc/systemd/user` (e.g. as root), `create-unit` writes the unit there
   instead and prints only a hint, so the file above would not contain the unit.

   The unit runs the podman-compose that created it, so run `create-unit` with your installed
   `podman-compose` command.

2. Register a project. Run this in the project directory:

   ```shell
   podman-compose systemd -a register
   ```

   This writes `~/.config/containers/compose/projects/<project>.env` with the project directory,
   compose files, project name and all `COMPOSE_*`/`PODMAN_*` variables from the shell and the
   env file in use. It does not create containers or enable the unit.

3. Start and enable the project:

   ```shell
   systemctl --user enable --now 'podman-compose@<project>'
   ```

   This is a normal systemd user unit. To keep user units running when you are not logged in,
   see `enable-linger` in [loginctl(1)](https://www.freedesktop.org/software/systemd/man/latest/loginctl.html).

Other actions:

* `podman-compose systemd -a list` (or `ls`) - list registered projects.
* `podman-compose systemd -a unregister` - remove the project's `.env` file. First stop and
  disable the unit with `systemctl --user disable --now 'podman-compose@<project>'`, because the
  unit cannot stop the project without that file. Run `unregister` like `register`: in the
  project directory, with the same `-p` or `COMPOSE_PROJECT_NAME` if one was used.

## Limitations

* The unit starts and stops the pod `pod_<project>`, so the project must run in that default
  pod. The unit fails if the pod is turned off or renamed by `x-podman: in_pod` (or
  `PODMAN_COMPOSE_IN_POD`), or by Docker Compose compatibility mode
  (`x-podman: docker_compose_compat: true` or `PODMAN_COMPOSE_DOCKER_COMPOSE_COMPAT=1`), which
  turns pods off by default.
* Shell variables other than `COMPOSE_*`/`PODMAN_*`, and flags like `--profile` or `--env-file`,
  are not saved. Put variables used in `${...}` into the project's `.env` file (or the
  `COMPOSE_ENV_FILES` files, if you use them), and instead of the flags set `COMPOSE_PROFILES`
  or `COMPOSE_ENV_FILES` when running `register`.
* The unit runs in the directory of the first compose file, and relative paths in `-f` and
  `COMPOSE_ENV_FILES` are resolved from there. Use absolute paths unless `register` is run in
  that directory.
* If you move the project or change which compose files or `COMPOSE_*` variables it uses, run
  `podman-compose systemd -a register` again.
