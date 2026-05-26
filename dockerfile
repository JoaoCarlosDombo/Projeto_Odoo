FROM odoo:latest


USER root

# Instalar bibliotecas adicionais, se necessário
RUN apt-get update && apt-get install -y \
    python3-pip \
    && rm -rf /var/lib/apt/lists/*

# Copiar requirements.txt se você tiver dependências Python extras
COPY requirements.txt /tmp/requirements.txt
RUN pip3 install --break-system-packages -r /tmp/requirements.txt

# Definir volume para addons personalizados
COPY ./addons /mnt/extra-addons
RUN chown -R odoo /mnt/extra-addons

USER odoo

