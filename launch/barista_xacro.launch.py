import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (DeclareLaunchArgument, IncludeLaunchDescription,
                            SetEnvironmentVariable)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch.conditions import IfCondition

def generate_launch_description():
    package_description = "barista_robot_description"
    xacro_file = 'barista_robot_model.urdf.xacro'

    pkg_share = get_package_share_directory(package_description)
    robot_desc_path = os.path.join(pkg_share, "xacro", xacro_file)
    rviz_config_dir = os.path.join(pkg_share, 'rviz', 'urdf_vis.rviz')

    # Launch argument: include the laser scanner or not
    include_laser = LaunchConfiguration('include_laser')
    declare_include_laser = DeclareLaunchArgument(
        'include_laser',
        default_value='true',
        description='Whether to include the laser scanner in the robot model'
    )

    gz_resource_path = SetEnvironmentVariable(
        name='GZ_SIM_RESOURCE_PATH',
        value=os.path.dirname(pkg_share)
    )

    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(get_package_share_directory('ros_gz_sim'),
                         'launch', 'gz_sim.launch.py')),
        launch_arguments={'gz_args': '-r empty.sdf'}.items()
    )

    # The include_laser argument is passed through to xacro
    robot_state_publisher_node = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher_node',
        emulate_tty=True,
        parameters=[{'use_sim_time': True,
                     'robot_description': ParameterValue(
                         Command(['xacro ', robot_desc_path,
                                  ' include_laser:=', include_laser]),
                         value_type=str)}],
        output="screen"
    )

    spawn_robot = Node(
        package='ros_gz_sim',
        executable='create',
        output='screen',
        arguments=['-topic', 'robot_description',
                   '-name', 'barista_robot',
                   '-x', '0', '-y', '0', '-z', '0.15'],
    )

    bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        output='screen',
        arguments=[
            '/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock',
            '/cmd_vel@geometry_msgs/msg/Twist]gz.msgs.Twist',
            '/odom@nav_msgs/msg/Odometry[gz.msgs.Odometry',
            '/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan',
            '/joint_states@sensor_msgs/msg/JointState[gz.msgs.Model',
            '/tf@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V',
        ],
        parameters=[{'use_sim_time': True}],
    )

    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        output='screen',
        name='rviz_node',
        parameters=[{'use_sim_time': True}],
        arguments=['-d', rviz_config_dir]
    )

        # Only bridge the laser when the laser is actually there
    laser_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        name='laser_bridge',
        output='screen',
        arguments=['/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan'],
        parameters=[{'use_sim_time': True}],
        condition=IfCondition(include_laser)
    )

    return LaunchDescription([
        declare_include_laser,
        gz_resource_path,
        gazebo,
        robot_state_publisher_node,
        spawn_robot,
        bridge,
        laser_bridge,
        rviz_node
    ])