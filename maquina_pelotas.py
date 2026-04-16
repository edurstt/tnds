import os
import rclpy
from rclpy.node import Node

class CanonTenis(Node):
    def __init__(self):
        super().__init__('canon_tenis')
        self.timer = self.create_timer(1.2, self.lanzar_saque) # Cada 1.2s
        self.contador = 0

    def lanzar_saque(self):
        self.contador += 1
        # Cada 10, un LET. El resto, CLEAN.
        es_let = (self.contador % 10 == 0)
        z = 1.05 if es_let else 2.5
        y = 0.0 # Recto para no fallar
        
        # Comando optimizado
        cmd = (f"gz service -s /world/tennis_world/set_pose "
               f"--reqtype gz.msgs.Pose --reptype gz.msgs.Boolean --timeout 100 "
               f"--req 'name: \"ball\", position: {{x: 0, y: {y}, z: {z}}}' > /dev/null 2>&1 &")
        os.system(cmd)
        
        if es_let:
            self.get_logger().warn(f'🔥 TIRO #{self.contador}: ¡FORZANDO LET!')
        else:
            self.get_logger().info(f'🎾 Tiro #{self.contador}: Enviado')

def main():
    rclpy.init(); rclpy.spin(CanonTenis()); rclpy.shutdown()

if __name__ == '__main__': main()
