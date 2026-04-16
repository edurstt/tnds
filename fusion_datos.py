import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Pose
from std_msgs.msg import String
from rclpy.qos import QoSProfile, ReliabilityPolicy
import time

class RadarTest(Node):
    def __init__(self):
        super().__init__('radar_test')
        qos = QoSProfile(reliability=ReliabilityPolicy.BEST_EFFORT, depth=5)
        self.sub = self.create_subscription(Pose, '/ball_pose', self.cb, qos)
        self.pub = self.create_publisher(String, '/tnds/let_status', 10)
        
        self.ultimo_disparo = 0
        self.get_logger().info('📡 RADAR ONLINE - Escuchando el canal principal.')

    def cb(self, msg):
        z = msg.position.z
        ahora = time.time()
        
        # Filtro de 1.5 segundos: Ignora la caída de la bola tras el saque
        if ahora - self.ultimo_disparo < 1.5:
            return

        # LÓGICA DE SAQUE:
        # Si la bola sale alta (2.5m en tu lanzador), es CLEAN
        if z > 1.5:
            self.enviar_a_web("CLEAN", z)
        # Si la bola sale baja directamente (1.05m en el lanzador), es LET
        elif 0.8 < z <= 1.15:
            self.enviar_a_web("LET", z)

    def enviar_a_web(self, estado, altura):
        out = String()
        out.data = estado
        self.pub.publish(out)
        self.ultimo_disparo = time.time()
        # Este mensaje es clave, si sale aquí y no en la web, el fallo es la web.
        self.get_logger().warn(f"🎾 SAQUE DETECTADO (Z={altura:.2f}m) -> Avisando a la Web: {estado}")

def main():
    rclpy.init(); rclpy.spin(RadarTest()); rclpy.shutdown()

if __name__ == '__main__': main()
