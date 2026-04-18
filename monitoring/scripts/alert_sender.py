import time
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import requests
import logging

# 配置日志记录器
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('alert-sender')

class AlertSender:
    def __init__(self):
        self.smtp_server = 'smtp.example.com'
        self.smtp_port = 587
        self.smtp_user = 'alerts@example.com'
        self.smtp_password = 'your-password'
        self.slack_webhook = 'https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK'
    
    def send_email_alert(self, subject, message, recipient='admin@example.com'):
        """发送邮件告警"""
        try:
            msg = MIMEMultipart()
            msg['From'] = self.smtp_user
            msg['To'] = recipient
            msg['Subject'] = subject
            msg.attach(MIMEText(message, 'plain'))
            
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_user, self.smtp_password)
                server.send_message(msg)
            
            logger.info(f"Email alert sent to {recipient}")
        except Exception as e:
            logger.error(f"Error sending email alert: {e}")
    
    def send_slack_alert(self, message, channel='#alerts'):
        """发送Slack告警"""
        try:
            payload = {
                'channel': channel,
                'text': message
            }
            response = requests.post(self.slack_webhook, json=payload)
            response.raise_for_status()
            logger.info(f"Slack alert sent to {channel}")
        except Exception as e:
            logger.error(f"Error sending Slack alert: {e}")
    
    def send_alert(self, severity, subject, message):
        """根据严重程度发送告警"""
        if severity == 'critical':
            # 发送邮件和Slack告警
            self.send_email_alert(f"[CRITICAL] {subject}", message)
            self.send_slack_alert(f"*CRITICAL*: {subject}\n{message}")
        elif severity == 'warning':
            # 发送邮件告警
            self.send_email_alert(f"[WARNING] {subject}", message)
        elif severity == 'info':
            # 只记录日志
            logger.info(f"[INFO] {subject}: {message}")

if __name__ == '__main__':
    # 示例用法
    alert_sender = AlertSender()
    
    # 发送测试告警
    alert_sender.send_alert('warning', 'High CPU Usage', 'CPU usage is above 80% for 5 minutes')
    alert_sender.send_alert('critical', 'Pipeline Error', 'Error occurred during pipeline processing')