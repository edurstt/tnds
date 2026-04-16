from setuptools import setup
from glob import glob
import os

package_name = 'tnds_sim'

def install_recursive(source_dir, install_base):
    """
    Instala recursivamente todos los ficheros dentro de source_dir
    preservando estructura relativa dentro de install_base.
    Ej: models/court/meshes/a.dae -> share/tnds_sim/models/court/meshes/a.dae
    """
    data = []
    if not os.path.isdir(source_dir):
        return data

    for root, _, files in os.walk(source_dir):
        # Filtra ficheros no deseados si quieres (opcional)
        files = [f for f in files if not f.endswith(('.pyc', '.swp'))]
        if not files:
            continue

        rel = os.path.relpath(root, source_dir)
        dest = install_base if rel == '.' else os.path.join(install_base, rel)
        data.append((dest, [os.path.join(root, f) for f in files]))
    return data

data_files = [
    ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
    ('share/' + package_name, ['package.xml']),
    ('share/' + package_name + '/launch',  glob('launch/*.py')),
    ('share/' + package_name + '/worlds',  glob('worlds/*.sdf')),
    ('share/' + package_name + '/bridge',  glob('bridge/*.yaml')),
]

# 👇 Instala modelos recursivamente (court/model.sdf, model.config, meshes, materials, texturas…)
data_files += install_recursive(
    source_dir='models',
    install_base='share/' + package_name + '/models'
)

setup(
    name=package_name,
    version='0.0.1',
    packages=[package_name],  # ok si tu módulo tnds_sim no tiene subpaquetes
    data_files=data_files,
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='TNDS',
    maintainer_email='you@example.com',
    description='Gazebo world + bridges for TNDS',
    license='Apache-2.0',
    entry_points={'console_scripts': []},
)
