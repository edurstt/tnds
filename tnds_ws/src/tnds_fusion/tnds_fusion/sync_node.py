#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import rclpy
from rclpy.node import Node
from rclpy.parameter import Parameter
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy, DurabilityPolicy

from message_filters import Subscriber, ApproximateTimeSynchronizer

from sensor_msgs.msg import Image
from ros_gz_interfaces.msg import Contacts

import numpy as np
import cv2


class TNDSFusion(Node):
    """
    Nodo de fusión para TNDS:
      - Suscribe a imagen de cámara (/cam_left/image_raw)
      - Suscribe a contactos de red (/net/contact)
      - Sincroniza con ApproximateTimeSynchronizer
      - Detección muy simple de pelota por HSV + zona de banda
      - Muestra ventana de depuración y loguea LET/NO LET
    """

    def __init__(self):
        super().__init__('tnds_fusion')

        # --- Parámetros ajustables ---
        self.declare_parameters('', [
            # Umbrales HSV (aprox. pelota de tenis; ajusta si hace falta)
            ('hsv_low',  [20, 60,  60]),
            ('hsv_high', [45, 255, 255]),
            # Fila (en px) donde cae la banda y su semialto (para 720p demo)
            ('net_row_px', 360),
            ('net_band_half_height', 12),
            # Sincronización
            ('sync_slop', 0.01),    # 10 ms
            ('queue_size', 50),
            # Ventana para correlación temporal (no estrictamente usada aquí
            # porque el sincronizador ya empareja por tiempo)
            ('impact_window', 0.02),
            # Área mínima de contorno para aceptar la pelota
            ('min_ball_area', 80),
            # Mostrar ventana con debug
            ('debug_view', True),
        ])

        # --- QoS típicos: imagen best-effort, contactos reliable ---
        qos_image = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            history=HistoryPolicy.KEEP_LAST,
            depth=10,
            durability=DurabilityPolicy.VOLATILE
        )
        qos_contacts = QoSProfile(
            reliability=ReliabilityPolicy.RELIABLE,
            history=HistoryPolicy.KEEP_LAST,
            depth=10,
            durability=DurabilityPolicy.VOLATILE
        )

        # Suscriptores con message_filters (no usar create_subscription aquí)
        self.sub_img = Subscriber(self, Image, '/cam_left/image_raw', qos_profile=qos_image)
        self.sub_ctc = Subscriber(self, Contacts, '/net/contact', qos_profile=qos_contacts)

        slop = float(self.get_parameter('sync_slop').value)
        queue_size = int(self.get_parameter('queue_size').value)

        self.sync = ApproximateTimeSynchronizer(
            [self.sub_img, self.sub_ctc], queue_size, slop
        )
        self.sync.registerCallback(self.cb_sync)

        self.get_logger().info('TNDSFusion listo (sync imagen + contactos).')

    # ---------- Callbacks y utilidades ----------

    def cb_sync(self, img_msg: Image, ctc_msg: Contacts):
        """Callback sincronizado imagen+contactos."""
        img = self.rosimg_to_cv2(img_msg)
        if img is None:
            return

        hsv_low  = np.array(self.get_parameter('hsv_low').value, dtype=np.uint8)
        hsv_high = np.array(self.get_parameter('hsv_high').value, dtype=np.uint8)
        mask, center = self.detect_ball_hsv(img, hsv_low, hsv_high)
        if center is None:
            self.debug_draw(img, None, int(self.get_parameter('net_row_px').value),
                            int(self.get_parameter('net_band_half_height').value), False)
            return

        net_row = int(self.get_parameter('net_row_px').value)
        half_h  = int(self.get_parameter('net_band_half_height').value)
        in_band = (net_row - half_h) <= center[1] <= (net_row + half_h)

        contacts_count = len(ctc_msg.contacts)
        is_let = (contacts_count > 0) and in_band

        if is_let:
            self.get_logger().info('LET (contacto + cruce banda)')
        self.debug_draw(img, center, net_row, half_h, is_let)

    def rosimg_to_cv2(self, img_msg: Image):
        """Convierte sensor_msgs/Image a matriz OpenCV (BGR)."""
        try:
            enc = img_msg.encoding.lower()
            if enc not in ('bgr8', 'rgb8'):
                self.get_logger().warn(f'Encoding no soportado: {img_msg.encoding}')
                return None
            arr = np.frombuffer(img_msg.data, dtype=np.uint8)
            img = arr.reshape((img_msg.height, img_msg.width, 3))
            if enc == 'rgb8':
                img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
            return img
        except Exception as e:
            self.get_logger().error(f'rosimg_to_cv2 error: {e}')
            return None

    def detect_ball_hsv(self, bgr, low, high):
        """Detector simple por HSV: devuelve máscara y centro (x,y) o None."""
        hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, low, high)
        mask = cv2.medianBlur(mask, 5)
        cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        area_min = int(self.get_parameter('min_ball_area').value)
        best = None; best_area = 0
        for c in cnts:
            area = cv2.contourArea(c)
            if area > area_min and area > best_area:
                (x, y), radius = cv2.minEnclosingCircle(c)
                best = (int(x), int(y))
                best_area = area
        return mask, best

    def debug_draw(self, img, center, net_row, half_h, is_let):
        """Ventana de depuración (si debug_view=True)."""
        if not bool(self.get_parameter('debug_view').value):
            return
        vis = img.copy()
        # Banda
        cv2.line(vis, (0, net_row), (vis.shape[1]-1, net_row), (255,255,0), 1)
        cv2.rectangle(vis, (0, net_row - half_h),
                      (vis.shape[1]-1, net_row + half_h), (255,255,0), 1)
        # Pelota
        if center is not None:
            color = (0, 0, 255) if is_let else (0, 255, 0)
            cv2.circle(vis, center, 8, color, 2)
            cv2.putText(vis, "LET" if is_let else "NO LET", (20,40),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.2, color, 2, cv2.LINE_AA)
        cv2.imshow("TNDS debug", vis)
        cv2.waitKey(1)


def main():
    rclpy.init()
    node = TNDSFusion()
    if node.has_parameter('use_sim_time'):
        node.set_parameters([Parameter('use_sim_time', value=True)])
    else:
        node.declare_parameter('use_sim_time', True)
        
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.shutdown()
