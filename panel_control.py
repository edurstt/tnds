import tkinter as tk
import os

class MasterPanel:
    def __init__(self, root):
        self.root = root
        self.root.title("🎾 TNDS MASTER")
        self.root.geometry("320x480")
        self.root.configure(bg="#1e1e1e")
        
        # ELIMINADO EL ROS_DOMAIN_ID QUE CAUSABA EL BLOQUEO
        self.src_ros = "source /opt/ros/jazzy/setup.bash"
        self.src_ws = "source ~/Downloads/tnds_ws/install/setup.bash"
        
        tk.Label(root, text="Panel Centralizado", font=("Arial", 16, "bold"), bg="#1e1e1e", fg="white").pack(pady=15)
        
        self.btn("1. ARRANCAR GAZEBO", self.arrancar_gazebo, "#e67e22") 
        self.btn("2. ABRIR PUENTE (Bridge)", self.arrancar_bridge, "#9b59b6") 
        self.btn("3. ABRIR RADAR + WEB", self.arrancar_radar_web, "#3498db") 
        self.btn("4. INICIAR LANZADOR", self.arrancar_lanzador, "#2ecc71") 
        
        tk.Frame(root, height=2, bg="#555").pack(fill="x", pady=20, padx=20)
        self.btn("🛑 CERRAR TODO", self.matar_todo, "#e74c3c")

    def btn(self, txt, cmd, color):
        tk.Button(self.root, text=txt, command=cmd, bg=color, fg="white", font=("Arial", 11, "bold"), height=2).pack(fill="x", padx=20, pady=5)

    def lanzar_terminal(self, comando, titulo):
        cmd_completo = f"gnome-terminal --title='{titulo}' -- bash -c '{comando}; exec bash'"
        os.system(cmd_completo)

    def arrancar_gazebo(self):
        cmd = f"export LIBGL_ALWAYS_SOFTWARE=1 && {self.src_ros} && {self.src_ws} && ros2 launch tnds_sim sim_with_bridges.launch.py"
        self.lanzar_terminal(cmd, "1_GAZEBO")

    def arrancar_bridge(self):
        cmd = f"{self.src_ros} && ros2 run ros_gz_bridge parameter_bridge '/model/ball/pose@geometry_msgs/msg/Pose[gz.msgs.Pose' --ros-args -r /model/ball/pose:=/ball_pose"
        self.lanzar_terminal(cmd, "2_BRIDGE")

    def arrancar_radar_web(self):
        cmd_radar = f"{self.src_ros} && python3 ~/Downloads/fusion_datos.py"
        cmd_web = f"{self.src_ros} && ros2 launch rosbridge_server rosbridge_websocket_launch.xml"
        self.lanzar_terminal(cmd_radar, "3A_RADAR")
        self.lanzar_terminal(cmd_web, "3B_WEB_SERVER")

    def arrancar_lanzador(self):
        cmd = f"{self.src_ros} && python3 ~/Downloads/maquina_pelotas.py"
        self.lanzar_terminal(cmd, "4_LANZADOR")

    def matar_todo(self):
        os.system("killall -9 gz sim ruby python3 ros2 parameter_bridge 2>/dev/null")
        print("SISTEMA APAGADO.")

if __name__ == "__main__":
    root = tk.Tk()
    MasterPanel(root)
    root.mainloop()
