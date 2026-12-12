"""Run the installed local app; --lan optionally enables same-network phone access."""
import argparse
import socket
import threading
import webbrowser
from waitress import create_server
from app_postgis import create_app

def main():
    parser=argparse.ArgumentParser(description='EcoTrack local con roles')
    parser.add_argument('--port',type=int,default=5000)
    parser.add_argument('--lan',action='store_true',help='Permitir dispositivos de la misma red local')
    parser.add_argument('--no-browser',action='store_true')
    args=parser.parse_args()
    if not 1<=args.port<=65535: parser.error('El puerto debe estar entre 1 y 65535.')
    host='0.0.0.0' if args.lan else '127.0.0.1'
    app=create_app()
    try:
        server=create_server(app,host=host,port=args.port,threads=4)
    except OSError as error:
        print(f'No se pudo abrir el puerto {args.port}: {error}')
        print('Cierra otra instancia de EcoTrack o ejecuta: python iniciar.py --port 5001')
        return 1
    url=f'http://127.0.0.1:{args.port}'
    print(f'\nEcoTrack disponible en {url}\nDeja esta ventana abierta. Para cerrar: Ctrl+C.\n',flush=True)
    if args.lan:
        print(f'Modo red local. En el telefono usa http://IP_DE_ESTA_PC:{args.port}',flush=True)
        print('Consulta tu IPv4 con ipconfig (Windows) o hostname -I (Linux). Usa la misma red Wi-Fi.',flush=True)
    if not args.no_browser:
        opener=threading.Timer(.8,lambda:webbrowser.open(url));opener.daemon=True;opener.start()
    try:
        server.run()
    except KeyboardInterrupt:
        pass
    finally:
        simulation=app.extensions['simulation']
        with simulation.lock:
            simulation.advance();simulation.state['running']=False;simulation.save()
        server.close()
    return 0

if __name__=='__main__':
    raise SystemExit(main())
