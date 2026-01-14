import sqlite3
import os

def ver_base_datos():
    # Verificar si existe la base de datos
    if not os.path.exists('database.db'):
        print("❌ El archivo database.db no existe")
        print("💡 Ejecuta primero: python app.py")
        return
    
    # Conectar a la base de datos
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    print("=" * 60)
    print("🗄️  VISUALIZADOR DE BASE DE DATOS - MI CRUD FLASK")
    print("=" * 60)
    
    # Obtener todas las tablas
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tablas = cursor.fetchall()
    
    print(f"\n📁 TABLAS ENCONTRADAS: {len(tablas)}")
    
    for tabla in tablas:
        nombre_tabla = tabla[0]
        print(f"\n{'='*40}")
        print(f"📋 TABLA: {nombre_tabla}")
        print(f"{'='*40}")
        
        # Obtener estructura de la tabla
        cursor.execute(f"PRAGMA table_info({nombre_tabla})")
        columnas = cursor.fetchall()
        
        print("🏗️  ESTRUCTURA:")
        for columna in columnas:
            print(f"   ├─ {columna[1]} ({columna[2]})")
        
        # Obtener datos de la tabla
        cursor.execute(f"SELECT * FROM {nombre_tabla}")
        registros = cursor.fetchall()
        
        print(f"\n📊 REGISTROS: {len(registros)}")
        if registros:
            # Obtener nombres de columnas
            cursor.execute(f"PRAGMA table_info({nombre_tabla})")
            nombres_columnas = [col[1] for col in cursor.fetchall()]
            print(f"   └─ Columnas: {', '.join(nombres_columnas)}")
            
            for i, registro in enumerate(registros, 1):
                print(f"      {i}. {registro}")
        else:
            print("   └─ ⚠️  No hay registros")
    
    conn.close()
    print(f"\n{'='*60}")
    print("✅ Visualización completada")
    print("=" * 60)

def contar_registros():
    """Función para contar registros por tabla"""
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    print(f"\n📈 ESTADÍSTICAS:")
    print(f"{'-'*30}")
    
    tablas = ['usuarios', 'credenciales', 'perfiles']
    for tabla in tablas:
        try:
            cursor.execute(f"SELECT COUNT(*) FROM {tabla}")
            count = cursor.fetchone()[0]
            print(f"   {tabla}: {count} registros")
        except:
            print(f"   {tabla}: ❌ Tabla no existe")
    
    conn.close()

if __name__ == '__main__':
    ver_base_datos()
    contar_registros()
    
    # Mostrar información adicional
    print(f"\n💡 INFORMACIÓN ADICIONAL:")
    print(f"   - Ubicación BD: {os.path.abspath('database.db')}")
    print(f"   - Tamaño BD: {os.path.getsize('database.db')} bytes")
    print(f"\n🔧 COMANDOS ÚTILES:")
    print(f"   - Para usar SQLite: Descarga DB Browser desde sqlitebrowser.org")
    print(f"   - Para ejecutar la app: python app.py")