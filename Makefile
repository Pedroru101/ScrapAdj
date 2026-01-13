# Makefile - Scraper Distribuido
# Uso: make up1, make up2, ..., make up12

.PHONY: prepare up1 up2 up3 up4 up5 up6 up7 up8 up9 up10 up11 up12 down logs build

# Preparar JSONs (ejecutar una vez antes de usar las máquinas)
prepare:
	docker build -t scraper-preparar .
	docker run --rm -v $(PWD)/Remoto:/app/Remoto -v $(PWD)/data:/app/data scraper-preparar python preparar_remoto.py

# Build de la imagen
build:
	docker-compose -f docker-compose.remoto.yml build

# Máquinas 1-12
up1:
	docker-compose -f docker-compose.remoto.yml up --build maquina1

up2:
	docker-compose -f docker-compose.remoto.yml up --build maquina2

up3:
	docker-compose -f docker-compose.remoto.yml up --build maquina3

up4:
	docker-compose -f docker-compose.remoto.yml up --build maquina4

up5:
	docker-compose -f docker-compose.remoto.yml up --build maquina5

up6:
	docker-compose -f docker-compose.remoto.yml up --build maquina6

up7:
	docker-compose -f docker-compose.remoto.yml up --build maquina7

up8:
	docker-compose -f docker-compose.remoto.yml up --build maquina8

up9:
	docker-compose -f docker-compose.remoto.yml up --build maquina9

up10:
	docker-compose -f docker-compose.remoto.yml up --build maquina10

up11:
	docker-compose -f docker-compose.remoto.yml up --build maquina11

up12:
	docker-compose -f docker-compose.remoto.yml up --build maquina12

# Detener todos los contenedores
down:
	docker-compose -f docker-compose.remoto.yml down

# Ver logs
logs:
	docker-compose -f docker-compose.remoto.yml logs -f

# Scraper local (usa docker-compose.yml original)
local:
	docker-compose up --build
