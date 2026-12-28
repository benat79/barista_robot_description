import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, SetEnvironmentVariable
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

# One row per robot: name, color, spawn x, spawn y, loads the sensors system.
# Gazebo crashes if more than one robot loads it.
ROBOTS = [
    ('rick', 'red', '0.0', '0.0', 'true'),
    ('morty', 'blue', '1.5', '0.0', 'false'),
]


def generate_launch_description():
    pkg_share = get_package_share_directory('barista_robot_description')
    xacro_path = os.path.join(pkg_share, 'xacro', 'barista_robot_model.urdf.xacro')

    actions = [
        SetEnvironmentVariable(
            name='GZ_SIM_RESOURCE_PATH',
            value=os.path.dirname(pkg_share)),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(get_package_share_directory('ros_gz_sim'),
                             'launch', 'gz_sim.launch.py')),
            launch_arguments={'gz_args': '-r empty.sdf'}.items()),
    ]

    bridge_topics = [
        '/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock',
        '/tf@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V',
    ]

    for name, color, x, y, sensors in ROBOTS:
        # Publishes the model and the TF of the robot parts
        actions.append(Node(
            package='robot_state_publisher',
            executable='robot_state_publisher',
            name='robot_state_publisher',
            namespace=name,
            output='screen',
            parameters=[{
                'use_sim_time': True,
                'frame_prefix': name + '/',
                'robot_description': ParameterValue(
                    Command(['xacro ', xacro_path,
                             ' robot_name:=', name,
                             ' robot_color:=', color,
                             ' sensors_system:=', sensors]),
                    value_type=str)}]))

        # Puts the robot in Gazebo
        actions.append(Node(
            package='ros_gz_sim',
            executable='create',
            name='spawn',
            namespace=name,
            output='screen',
            arguments=['-name', name,
                       '-topic', '/' + name + '/robot_description',
                       '-x', x, '-y', y, '-z', '0.15']))

        # Joins the robot tree to world, at the same place where it spawns
        actions.append(Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            name='world_to_odom',
            namespace=name,
            output='screen',
            parameters=[{'use_sim_time': True}],
            arguments=['--x', x, '--y', y, '--z', '0',
                       '--roll', '0', '--pitch', '0', '--yaw', '0',
                       '--frame-id', 'world',
                       '--child-frame-id', name + '/odom']))

        bridge_topics += [
            '/' + name + '/cmd_vel@geometry_msgs/msg/Twist]gz.msgs.Twist',
            '/' + name + '/odom@nav_msgs/msg/Odometry[gz.msgs.Odometry',
            '/' + name + '/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan',
            '/' + name + '/joint_states@sensor_msgs/msg/JointState[gz.msgs.Model',
        ]

    actions.append(Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        name='bridge',
        output='screen',
        arguments=bridge_topics,
        parameters=[{'use_sim_time': True}]))

    actions.append(Node(
        package='rviz2',
        executable='rviz2',
        name='rviz',
        output='screen',
        arguments=['-d', os.path.join(pkg_share, 'rviz', 'two_robots.rviz')],
        parameters=[{'use_sim_time': True}]))

    return LaunchDescription(actions)