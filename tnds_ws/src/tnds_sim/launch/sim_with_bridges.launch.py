from launch import LaunchDescription
from launch.actions import ExecuteProcess
from launch_ros.actions import Node
from launch.actions import SetEnvironmentVariable
from launch.substitutions import EnvironmentVariable, PathJoinSubstitution, TextSubstitution
from launch_ros.substitutions import FindPackageShare

import os

from ament_index_python.packages import get_package_share_directory

def generate_launch_description():
    share_dir = get_package_share_directory('tnds_sim')
    world = os.path.join(share_dir, 'worlds', 'tennis_world.sdf')
    bridge_yaml = os.path.join(share_dir, 'bridge', 'camera_contacts.yaml')

    
    models_path = PathJoinSubstitution([FindPackageShare('tnds_sim'), 'models'])

    gz_path = [
        EnvironmentVariable('GZ_SIM_RESOURCE_PATH'),
        TextSubstitution(text=':'),
        models_path
    ]


    return LaunchDescription([
    
    
        SetEnvironmentVariable(name='GZ_SIM_RESOURCE_PATH', value=gz_path),

        # Gazebo Harmonic (arranca en modo "run")
        ExecuteProcess(
            cmd=['gz', 'sim', world, '-r'],
            output='screen'
        ),
        # Bridge GZ <-> ROS 2 (YAML con mapeos Image/Contacts/Clock)
        Node(
            package='ros_gz_bridge',
            executable='parameter_bridge',
            output='screen',
            arguments=['--ros-args', '-p', f'config_file:={bridge_yaml}']
        ),
    ])
