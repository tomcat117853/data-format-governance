import json
import os
import time
from datetime import datetime
from typing import Dict, List, Any

class QualityDashboard:
    def __init__(self, data_dir='data/quality'):
        """
        初始化数据质量看板
        
        Args:
            data_dir: 数据存储目录
        """
        self.data_dir = data_dir
        os.makedirs(self.data_dir, exist_ok=True)
        self.metrics = {}
        self.alerts = []

    def record_metrics(self, metrics: Dict[str, Any]):
        """
        记录质量指标
        
        Args:
            metrics: 质量指标字典
        """
        timestamp = datetime.now().isoformat()
        metrics['timestamp'] = timestamp
        
        # 更新内存中的指标
        self.metrics[timestamp] = metrics
        
        # 保存到文件
        self._save_metrics(metrics)
        
        # 检查是否需要触发告警
        self._check_alerts(metrics)

    def _save_metrics(self, metrics: Dict[str, Any]):
        """
        保存指标到文件
        
        Args:
            metrics: 质量指标字典
        """
        date_str = datetime.now().strftime('%Y%m%d')
        file_path = os.path.join(self.data_dir, f'metrics_{date_str}.jsonl')
        
        with open(file_path, 'a', encoding='utf-8') as f:
            f.write(json.dumps(metrics, ensure_ascii=False) + '\n')

    def _check_alerts(self, metrics: Dict[str, Any]):
        """
        检查是否需要触发告警
        
        Args:
            metrics: 质量指标字典
        """
        alerts = []
        
        # 检查文本长度异常
        if 'text_length' in metrics:
            if metrics['text_length'] < 10:
                alerts.append({
                    'level': 'warning',
                    'message': f'文本长度过短: {metrics["text_length"]}字符',
                    'timestamp': metrics['timestamp']
                })
            elif metrics['text_length'] > 10000:
                alerts.append({
                    'level': 'warning',
                    'message': f'文本长度过长: {metrics["text_length"]}字符',
                    'timestamp': metrics['timestamp']
                })
        
        # 检查PII信息
        if 'pii_detected' in metrics and metrics['pii_detected']:
            alerts.append({
                'level': 'critical',
                'message': f'检测到PII信息: {list(metrics["pii_detected"].keys())}',
                'timestamp': metrics['timestamp']
            })
        
        # 检查毒性分数
        if 'toxicity_score' in metrics and metrics['toxicity_score'] > 0.5:
            alerts.append({
                'level': 'critical',
                'message': f'毒性分数过高: {metrics["toxicity_score"]}',
                'timestamp': metrics['timestamp']
            })
        
        # 检查处理时间
        if 'processing_time' in metrics and metrics['processing_time'] > 10:
            alerts.append({
                'level': 'warning',
                'message': f'处理时间过长: {metrics["processing_time"]}秒',
                'timestamp': metrics['timestamp']
            })
        
        if alerts:
            self.alerts.extend(alerts)
            self._save_alerts(alerts)

    def _save_alerts(self, alerts: List[Dict[str, Any]]):
        """
        保存告警到文件
        
        Args:
            alerts: 告警列表
        """
        date_str = datetime.now().strftime('%Y%m%d')
        file_path = os.path.join(self.data_dir, f'alerts_{date_str}.jsonl')
        
        with open(file_path, 'a', encoding='utf-8') as f:
            for alert in alerts:
                f.write(json.dumps(alert, ensure_ascii=False) + '\n')

    def get_macro_view(self, time_range='24h'):
        """
        获取宏观视图
        
        Args:
            time_range: 时间范围
            
        Returns:
            宏观视图数据
        """
        # 计算时间范围
        end_time = datetime.now()
        if time_range == '24h':
            start_time = end_time.replace(hour=0, minute=0, second=0, microsecond=0)
        elif time_range == '7d':
            from datetime import timedelta
            start_time = end_time - timedelta(days=7)
        else:
            start_time = end_time.replace(hour=0, minute=0, second=0, microsecond=0)
        
        # 加载指标数据
        metrics = self._load_metrics(start_time, end_time)
        
        # 计算统计数据
        if not metrics:
            return {
                'total_samples': 0,
                'average_text_length': 0,
                'pii_detection_rate': 0,
                'toxicity_rate': 0,
                'average_processing_time': 0,
                'alert_count': 0,
                'health_score': 100
            }
        
        total_samples = len(metrics)
        text_lengths = [m.get('text_length', 0) for m in metrics]
        pii_count = sum(1 for m in metrics if m.get('pii_detected', False))
        toxicity_count = sum(1 for m in metrics if m.get('toxicity_score', 0) > 0.5)
        processing_times = [m.get('processing_time', 0) for m in metrics if 'processing_time' in m]
        
        average_text_length = sum(text_lengths) / total_samples if text_lengths else 0
        pii_detection_rate = pii_count / total_samples * 100 if total_samples > 0 else 0
        toxicity_rate = toxicity_count / total_samples * 100 if total_samples > 0 else 0
        average_processing_time = sum(processing_times) / len(processing_times) if processing_times else 0
        
        # 计算健康分数
        health_score = 100
        if pii_detection_rate > 10:
            health_score -= pii_detection_rate * 2
        if toxicity_rate > 5:
            health_score -= toxicity_rate * 3
        if average_processing_time > 5:
            health_score -= (average_processing_time - 5) * 2
        health_score = max(0, min(100, health_score))
        
        return {
            'total_samples': total_samples,
            'average_text_length': round(average_text_length, 2),
            'pii_detection_rate': round(pii_detection_rate, 2),
            'toxicity_rate': round(toxicity_rate, 2),
            'average_processing_time': round(average_processing_time, 2),
            'alert_count': len([a for a in self.alerts if start_time.isoformat() <= a['timestamp'] <= end_time.isoformat()]),
            'health_score': round(health_score, 2)
        }

    def get_meso_view(self, group_by='hour'):
        """
        获取中观视图
        
        Args:
            group_by: 分组方式 (hour, day)
            
        Returns:
            中观视图数据
        """
        # 加载最近7天的指标
        from datetime import timedelta
        end_time = datetime.now()
        start_time = end_time - timedelta(days=7)
        metrics = self._load_metrics(start_time, end_time)
        
        # 按时间分组
        grouped_metrics = {}
        for metric in metrics:
            timestamp = datetime.fromisoformat(metric['timestamp'])
            if group_by == 'hour':
                key = timestamp.strftime('%Y-%m-%d %H:00')
            else:
                key = timestamp.strftime('%Y-%m-%d')
            
            if key not in grouped_metrics:
                grouped_metrics[key] = []
            grouped_metrics[key].append(metric)
        
        # 计算每组的统计数据
        result = []
        for key, group in sorted(grouped_metrics.items()):
            text_lengths = [m.get('text_length', 0) for m in group]
            pii_count = sum(1 for m in group if m.get('pii_detected', False))
            toxicity_count = sum(1 for m in group if m.get('toxicity_score', 0) > 0.5)
            
            result.append({
                'time': key,
                'count': len(group),
                'average_text_length': sum(text_lengths) / len(text_lengths) if text_lengths else 0,
                'pii_detection_rate': pii_count / len(group) * 100 if group else 0,
                'toxicity_rate': toxicity_count / len(group) * 100 if group else 0
            })
        
        return result

    def get_micro_view(self, sample_id=None):
        """
        获取微观视图
        
        Args:
            sample_id: 样本ID
            
        Returns:
            微观视图数据
        """
        # 加载最近的指标
        end_time = datetime.now()
        start_time = end_time.replace(hour=0, minute=0, second=0, microsecond=0)
        metrics = self._load_metrics(start_time, end_time)
        
        if sample_id:
            # 查找特定样本
            for metric in metrics:
                if metric.get('sample_id') == sample_id:
                    return metric
            return None
        else:
            # 返回最近的几个样本
            return sorted(metrics, key=lambda x: x['timestamp'], reverse=True)[:10]

    def _load_metrics(self, start_time, end_time):
        """
        加载指定时间范围内的指标
        
        Args:
            start_time: 开始时间
            end_time: 结束时间
            
        Returns:
            指标列表
        """
        metrics = []
        
        # 查找并加载文件
        date_range = []
        current_date = start_time
        while current_date <= end_time:
            date_range.append(current_date.strftime('%Y%m%d'))
            current_date = current_date.replace(day=current_date.day + 1)
        
        for date_str in date_range:
            file_path = os.path.join(self.data_dir, f'metrics_{date_str}.jsonl')
            if os.path.exists(file_path):
                with open(file_path, 'r', encoding='utf-8') as f:
                    for line in f:
                        try:
                            metric = json.loads(line)
                            metric_time = datetime.fromisoformat(metric['timestamp'])
                            if start_time <= metric_time <= end_time:
                                metrics.append(metric)
                        except:
                            pass
        
        return metrics

    def get_alerts(self, level=None, time_range='24h'):
        """
        获取告警信息
        
        Args:
            level: 告警级别
            time_range: 时间范围
            
        Returns:
            告警列表
        """
        # 计算时间范围
        end_time = datetime.now()
        if time_range == '24h':
            start_time = end_time.replace(hour=0, minute=0, second=0, microsecond=0)
        elif time_range == '7d':
            from datetime import timedelta
            start_time = end_time - timedelta(days=7)
        else:
            start_time = end_time.replace(hour=0, minute=0, second=0, microsecond=0)
        
        # 加载告警数据
        alerts = []
        date_range = []
        current_date = start_time
        while current_date <= end_time:
            date_range.append(current_date.strftime('%Y%m%d'))
            current_date = current_date.replace(day=current_date.day + 1)
        
        for date_str in date_range:
            file_path = os.path.join(self.data_dir, f'alerts_{date_str}.jsonl')
            if os.path.exists(file_path):
                with open(file_path, 'r', encoding='utf-8') as f:
                    for line in f:
                        try:
                            alert = json.loads(line)
                            alert_time = datetime.fromisoformat(alert['timestamp'])
                            if start_time <= alert_time <= end_time:
                                if level is None or alert['level'] == level:
                                    alerts.append(alert)
                        except:
                            pass
        
        return sorted(alerts, key=lambda x: x['timestamp'], reverse=True)

    def generate_report(self, time_range='24h'):
        """
        生成质量报告
        
        Args:
            time_range: 时间范围
            
        Returns:
            质量报告
        """
        macro_view = self.get_macro_view(time_range)
        meso_view = self.get_meso_view()
        recent_alerts = self.get_alerts(time_range=time_range)
        recent_samples = self.get_micro_view()
        
        report = {
            'generated_at': datetime.now().isoformat(),
            'time_range': time_range,
            'macro_view': macro_view,
            'meso_view': meso_view,
            'recent_alerts': recent_alerts[:5],
            'recent_samples': recent_samples,
            'recommendations': self._generate_recommendations(macro_view)
        }
        
        # 保存报告
        report_path = os.path.join(self.data_dir, f'report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json')
        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        
        return report

    def _generate_recommendations(self, macro_view):
        """
        生成优化建议
        
        Args:
            macro_view: 宏观视图数据
            
        Returns:
            建议列表
        """
        recommendations = []
        
        if macro_view['pii_detection_rate'] > 10:
            recommendations.append('建议加强PII检测和脱敏处理')
        
        if macro_view['toxicity_rate'] > 5:
            recommendations.append('建议加强毒性内容过滤')
        
        if macro_view['average_processing_time'] > 5:
            recommendations.append('建议优化处理流程，减少处理时间')
        
        if macro_view['average_text_length'] < 100:
            recommendations.append('建议检查输入数据质量，文本长度过短')
        
        if macro_view['health_score'] < 80:
            recommendations.append('系统健康分数较低，建议全面检查')
        
        if not recommendations:
            recommendations.append('系统运行正常，继续保持')
        
        return recommendations

    def clear_old_data(self, days=30):
        """
        清理旧数据
        
        Args:
            days: 保留天数
        """
        from datetime import timedelta
        cutoff_date = datetime.now() - timedelta(days=days)
        cutoff_str = cutoff_date.strftime('%Y%m%d')
        
        # 清理指标文件
        for file in os.listdir(self.data_dir):
            if file.startswith('metrics_') and file.endswith('.jsonl'):
                file_date = file[8:16]  # 提取日期部分
                if file_date < cutoff_str:
                    file_path = os.path.join(self.data_dir, file)
                    os.remove(file_path)
        
        # 清理告警文件
        for file in os.listdir(self.data_dir):
            if file.startswith('alerts_') and file.endswith('.jsonl'):
                file_date = file[7:15]  # 提取日期部分
                if file_date < cutoff_str:
                    file_path = os.path.join(self.data_dir, file)
                    os.remove(file_path)
        
        # 清理旧报告
        for file in os.listdir(self.data_dir):
            if file.startswith('report_') and file.endswith('.json'):
                file_date = file[7:15]  # 提取日期部分
                if file_date < cutoff_str:
                    file_path = os.path.join(self.data_dir, file)
                    os.remove(file_path)