import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch.actions import SetEnvironmentVariable



def generate_launch_description():
    package_description = "barista_robot_description"
    urdf_file = 'barista_robot_model.urdf'

    pkg_share = get_package_share_directory(package_description)
    robot_desc_path = os.path.join(pkg_share, "urdf", urdf_file)
    rviz_config_dir = os.path.join(pkg_share, 'rviz', 'urdf_vis.rviz')

    # 1. Start Gazebo Sim with an empty world
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(get_package_share_directory('ros_gz_sim'),
                         'launch', 'gz_sim.launch.py')),
        launch_arguments={'gz_args': '-r empty.sdf'}.items()
    )

    # 2. Publish the URDF on the /robot_description topic
    robot_state_publisher_node = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher_node',
        emulate_tty=True,
        parameters=[{'use_sim_time': True,
                     'robot_description': ParameterValue(
                         Command(['xacro ', robot_desc_path]), value_type=str)}],
        output="screen"
    )

    # 3. Spawn the robot into Gazebo, reading the URDF from the topic
    spawn_robot = Node(
        package='ros_gz_sim',
        executable='create',
        output='screen',
        arguments=['-topic', 'robot_description',
                   '-name', 'barista_robot',
                   '-x', '0', '-y', '0', '-z', '0.15'],
    )

    # 4. Bridge: translates between Gazebo Transport and ROS 2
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

    # 5. RViz with the saved configuration
    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        output='screen',
        name='rviz_node',
        parameters=[{'use_sim_time': True}],
        arguments=['-d', rviz_config_dir]
    )

        # Gazebo resolves package:// paths using this variable
    gz_resource_path = SetEnvironmentVariable(
        name='GZ_SIM_RESOURCE_PATH',
        value=os.path.dirname(pkg_share)
    )

    return LaunchDescription([
        gz_resource_path,
        gazebo,
        robot_state_publisher_node,
        spawn_robot,
        bridge,
        rviz_node
    ])