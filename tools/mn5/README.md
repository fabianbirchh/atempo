# PEGasus en MareNostrum 5

Para lo pesado y repetitivo: experimentos del modelo en paralelo, bootstrap (#36), modelo retador (#37).
El MareNostrum **no tiene internet**: las librerías se llevan descargadas.

## Montarlo (una vez)

1. **Conexión maestra** (la contraseña se escribe una vez; dura 4 h). El servidor no acepta nuestra clave SSH (se añadió a `authorized_keys`, pero la rechaza), así que todo va por esta conexión:
   ```bash
   ssh -o ControlMaster=yes -o "ControlPath=~/.ssh/mn5-%r@%h" -o ControlPersist=4h -fN <usuario>@alogin1.bsc.es
   ```

2. **Librerías para Linux y Python 3.9**, en el portátil:
   ```bash
   pip download -r requirements-mn5.txt -d wheels --only-binary=:all: --implementation cp --python-version 3.9 --platform manylinux2014_x86_64 --platform manylinux_2_17_x86_64 --platform manylinux_2_28_x86_64
   ```
3. **Copiar** librerías, código (`git archive`) y el zip de PRO-ACT a `~/pegasus/` (carpeta privada, `chmod 700`).
4. **Instalar sin internet** en el MareNostrum:
   ```bash
   /usr/bin/python3 -m venv ~/pegasus/.venv
   ~/pegasus/.venv/bin/pip install --no-index --find-links ~/pegasus/wheels -r requirements-mn5.txt
   ```

Estructura en el MareNostrum:

```
~/pegasus/
├── .venv/          entorno con las librerías
├── wheels/         librerías descargadas
├── code/           el repo (con data/raw/ descomprimido)
└── runs/<job>_<n>/ un experimento por carpeta (models/, reports/, train.log)
```

## Lanzar experimentos

```bash
cd ~/pegasus && sbatch code/tools/mn5/experimentos.slurm   # E0 + 2 sensibilidades en paralelo
squeue -u $USER
```

Para añadir experimentos (E1-E7 de docs/15), se añade un caso al `case` del script y se amplía `--array`.

## Normas

- Los datos reales están solo en `~/pegasus/` (privada). **Nada se sube a GitHub** salvo tablas agregadas.
- Cuenta `nct_404`, colas de CPU: `gp_debug` (2 h) y `gp_training` (2 días). Las de GPU (`acc_*`) no nos sirven.
- Al acabar la hackathon: borrar `~/pegasus/` y la línea de nuestra clave en `~/.ssh/authorized_keys`.
