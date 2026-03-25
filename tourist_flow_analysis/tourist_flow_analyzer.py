# -*- coding: utf-8 -*-
"""
文旅景区客流分析系统
功能：景区客流数据处理、多维度分析、可视化图表生成、运营建议输出
作者：AI Assistant
版本：1.0.0
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from datetime import datetime
import os
import sys
import warnings
warnings.filterwarnings('ignore')

# ==================== 配置区域（用户可根据需要修改）====================

# 数据文件路径（支持CSV和Excel格式）
DATA_FILE_PATH = "data/sample_visitor_data.csv"  # 修改为您的数据文件路径

# 输出目录
OUTPUT_DIR = "output"

# 节假日列表（用于标注节假日客流）
HOLIDAYS = [
    "2024-01-01",  # 元旦
    "2024-02-10", "2024-02-11", "2024-02-12",  # 春节
    "2024-02-13", "2024-02-14", "2024-02-15",
    "2024-02-16", "2024-02-17",
    "2024-04-04", "2024-04-05", "2024-04-06",  # 清明
]

# 图表配色方案（景区风格）
COLOR_SCHEME = {
    'primary': '#2E86AB',      # 主色调-湖蓝
    'secondary': '#A23B72',    # 辅助色-紫红
    'accent': '#F18F01',       # 强调色-橙黄
    'success': '#C73E1D',      # 成功/高值-深红
    'light': '#E8F4F8',        # 浅色背景
    'dark': '#1B4965',         # 深色文字
    'weekday': '#5FA8D3',      # 工作日
    'holiday': '#F18F01',      # 节假日
}

# ==================== 字体配置 ====================

def setup_chinese_font():
    """配置中文字体支持 - 强制使用系统中文字体"""
    
    # 清除之前的字体设置
    plt.rcdefaults()
    
    # 强制设置中文字体 - 按优先级尝试
    chinese_fonts = ['SimHei', 'Microsoft YaHei', 'SimSun', 'NSimSun', 'FangSong', 'KaiTi']
    
    # 找到第一个可用的中文字体
    available_font = None
    for font in fm.fontManager.ttflist:
        if font.name in chinese_fonts:
            available_font = font.name
            break
    
    if available_font:
        # 强制设置所有字体相关参数
        plt.rcParams['font.sans-serif'] = [available_font, 'DejaVu Sans']
        plt.rcParams['font.family'] = 'sans-serif'
        plt.rcParams['axes.unicode_minus'] = False
        
        # 设置全局字体大小
        plt.rcParams['font.size'] = 11
        plt.rcParams['axes.titlesize'] = 14
        plt.rcParams['axes.labelsize'] = 12
        plt.rcParams['xtick.labelsize'] = 10
        plt.rcParams['ytick.labelsize'] = 10
        plt.rcParams['legend.fontsize'] = 10
        
        print(f"✓ 成功设置中文字体: {available_font}")
    else:
        print("⚠ 警告: 未找到合适的中文字体，图表中的中文可能显示为方框")
        print("  建议安装: SimHei (黑体) 或 Microsoft YaHei (微软雅黑)")
    
    # 设置全局图表参数
    plt.rcParams['figure.dpi'] = 150
    plt.rcParams['savefig.dpi'] = 150
    plt.rcParams['figure.autolayout'] = True
    plt.rcParams['savefig.dpi'] = 150
    plt.rcParams['font.size'] = 11
    plt.rcParams['axes.titlesize'] = 14
    plt.rcParams['axes.labelsize'] = 12
    plt.rcParams['xtick.labelsize'] = 10
    plt.rcParams['ytick.labelsize'] = 10
    plt.rcParams['legend.fontsize'] = 10
    plt.rcParams['figure.autolayout'] = True


# ==================== 数据加载与处理 ====================

class DataProcessor:
    """数据处理器：负责数据加载、清洗和转换"""
    
    def __init__(self, file_path):
        self.file_path = file_path
        self.raw_data = None
        self.processed_data = None
        self.cleaning_log = []
        
    def load_data(self):
        """加载数据文件（支持CSV和Excel）"""
        print("\n" + "="*50)
        print("【1/5】数据加载")
        print("="*50)
        
        if not os.path.exists(self.file_path):
            raise FileNotFoundError(f"数据文件不存在: {self.file_path}")
        
        file_ext = os.path.splitext(self.file_path)[1].lower()
        
        try:
            if file_ext in ['.csv']:
                # 尝试不同编码
                for encoding in ['utf-8-sig', 'utf-8', 'gbk', 'gb2312']:
                    try:
                        self.raw_data = pd.read_csv(self.file_path, encoding=encoding)
                        print(f"✓ 成功加载CSV文件 (编码: {encoding})")
                        break
                    except UnicodeDecodeError:
                        continue
            elif file_ext in ['.xlsx', '.xls']:
                self.raw_data = pd.read_excel(self.file_path)
                print(f"✓ 成功加载Excel文件")
            else:
                raise ValueError(f"不支持的文件格式: {file_ext}")
            
            print(f"  - 原始记录数: {len(self.raw_data)}")
            print(f"  - 字段列表: {list(self.raw_data.columns)}")
            
        except Exception as e:
            raise Exception(f"数据加载失败: {str(e)}")
        
        return self
    
    def validate_and_clean(self):
        """数据验证与清洗"""
        print("\n" + "="*50)
        print("【2/5】数据清洗")
        print("="*50)
        
        df = self.raw_data.copy()
        original_count = len(df)
        
        # 标准化列名（处理可能的空格和大小写问题）
        df.columns = df.columns.str.strip()
        
        # 必需的字段映射（支持多种可能的列名）
        column_mapping = {
            '游客ID': ['游客ID', '游客id', 'visitor_id', 'VisitorID', 'ID', 'id'],
            '入园日期': ['入园日期', '日期', 'date', 'Date', 'visit_date'],
            '入园时段': ['入园时段', '时段', 'time_slot', 'TimeSlot', '入园时间'],
            '性别': ['性别', 'gender', 'Gender', 'sex', 'Sex'],
            '年龄': ['年龄', 'age', 'Age'],
            '来源省份': ['来源省份', '省份', 'province', 'Province', '来源地'],
            '游玩时长': ['游玩时长', '时长', 'duration', 'Duration', '游玩时间'],
            '消费金额': ['消费金额', '消费', 'amount', 'Amount', 'consumption'],
            '景点打卡': ['景点打卡', '景点', 'attractions', 'Attractions', '打卡'],
            '满意度评分': ['满意度评分', '满意度', 'satisfaction', 'Satisfaction', '评分']
        }
        
        # 自动匹配列名
        actual_columns = {}
        for standard_name, possible_names in column_mapping.items():
            for col in df.columns:
                if col in possible_names:
                    actual_columns[standard_name] = col
                    break
        
        # 检查必需字段
        required_fields = ['游客ID', '入园日期', '入园时段', '性别', '年龄', 
                          '来源省份', '游玩时长', '消费金额', '景点打卡', '满意度评分']
        
        missing_fields = [f for f in required_fields if f not in actual_columns]
        
        if missing_fields:
            print(f"⚠ 警告: 缺少以下字段，将使用默认值: {missing_fields}")
            # 为缺失字段添加默认值
            for field in missing_fields:
                if field == '游客ID':
                    df[field] = [f"V{i:06d}" for i in range(1, len(df) + 1)]
                elif field == '入园日期':
                    df[field] = datetime.now().strftime("%Y-%m-%d")
                elif field == '入园时段':
                    df[field] = "09:00-10:00"
                elif field == '性别':
                    df[field] = np.random.choice(['男', '女'], len(df))
                elif field == '年龄':
                    df[field] = np.random.randint(18, 70, len(df))
                elif field == '来源省份':
                    df[field] = "未知"
                elif field == '游玩时长':
                    df[field] = 120
                elif field == '消费金额':
                    df[field] = 100
                elif field == '景点打卡':
                    df[field] = "入口广场"
                elif field == '满意度评分':
                    df[field] = 4.0
                actual_columns[field] = field
        
        # 重命名列
        rename_map = {v: k for k, v in actual_columns.items()}
        df = df.rename(columns=rename_map)
        
        # 数据类型转换
        try:
            df['入园日期'] = pd.to_datetime(df['入园日期'], errors='coerce')
        except:
            df['入园日期'] = pd.to_datetime(datetime.now())
        
        # 数值字段转换
        numeric_fields = ['年龄', '游玩时长', '消费金额', '满意度评分']
        for field in numeric_fields:
            df[field] = pd.to_numeric(df[field], errors='coerce')
        
        # 清洗规则1: 游玩时长<10分钟视为无效数据
        invalid_duration = df['游玩时长'] < 10
        invalid_count = invalid_duration.sum()
        if invalid_count > 0:
            df = df[~invalid_duration]
            self.cleaning_log.append(f"过滤游玩时长<10分钟记录: {invalid_count}条")
            print(f"✓ 过滤游玩时长<10分钟记录: {invalid_count}条")
        
        # 清洗规则2: 消费金额<0置0
        negative_consumption = df['消费金额'] < 0
        negative_count = negative_consumption.sum()
        if negative_count > 0:
            df.loc[negative_consumption, '消费金额'] = 0
            self.cleaning_log.append(f"消费金额<0置0处理: {negative_count}条")
            print(f"✓ 消费金额<0置0处理: {negative_count}条")
        
        # 清洗规则3: 处理缺失值
        for field in ['性别', '来源省份', '景点打卡']:
            if df[field].isna().any():
                df[field] = df[field].fillna("未知")
        
        # 年龄缺失值用中位数填充
        if df['年龄'].isna().any():
            median_age = df['年龄'].median()
            df['年龄'] = df['年龄'].fillna(median_age)
        
        # 满意度缺失值用均值填充
        if df['满意度评分'].isna().any():
            mean_sat = df['满意度评分'].mean()
            df['满意度评分'] = df['满意度评分'].fillna(mean_sat)
        
        self.processed_data = df
        final_count = len(df)
        
        print(f"  - 清洗后记录数: {final_count}")
        print(f"  - 删除记录数: {original_count - final_count}")
        
        return self
    
    def transform_data(self):
        """数据转换：添加派生字段"""
        print("\n" + "="*50)
        print("【3/5】数据转换")
        print("="*50)
        
        df = self.processed_data.copy()
        
        # 1. 入园日期拆分：周几
        df['周几'] = df['入园日期'].dt.day_name()
        weekday_map = {
            'Monday': '周一', 'Tuesday': '周二', 'Wednesday': '周三',
            'Thursday': '周四', 'Friday': '周五', 'Saturday': '周六', 'Sunday': '周日'
        }
        df['周几'] = df['周几'].map(weekday_map)
        
        # 2. 是否节假日
        df['是否节假日'] = df['入园日期'].dt.strftime('%Y-%m-%d').isin(HOLIDAYS)
        df['日期类型'] = df['是否节假日'].map({True: '节假日', False: '工作日'})
        
        # 3. 年龄分组
        def age_group(age):
            if age < 25:
                return '18-24岁'
            elif age < 35:
                return '25-34岁'
            elif age < 45:
                return '35-44岁'
            elif age < 55:
                return '45-54岁'
            else:
                return '55岁以上'
        
        df['年龄分组'] = df['年龄'].apply(age_group)
        
        # 4. 景点打卡拆分统计
        def count_attractions(attraction_str):
            if pd.isna(attraction_str) or attraction_str == "未知":
                return 0
            return len(str(attraction_str).split('|'))
        
        df['打卡景点数'] = df['景点打卡'].apply(count_attractions)
        
        # 5. 消费等级
        def consumption_level(amount):
            if amount < 50:
                return '低消费'
            elif amount < 150:
                return '中消费'
            elif amount < 300:
                return '高消费'
            else:
                return '超高消费'
        
        df['消费等级'] = df['消费金额'].apply(consumption_level)
        
        # 6. 满意度等级
        def satisfaction_level(score):
            if score >= 4.5:
                return '非常满意'
            elif score >= 4.0:
                return '满意'
            elif score >= 3.0:
                return '一般'
            else:
                return '不满意'
        
        df['满意度等级'] = df['满意度评分'].apply(satisfaction_level)
        
        # 7. 月份
        df['月份'] = df['入园日期'].dt.strftime('%Y年%m月')
        df['日期'] = df['入园日期'].dt.strftime('%Y-%m-%d')
        
        self.processed_data = df
        
        print("✓ 数据转换完成，新增字段:")
        print("  - 周几、是否节假日、日期类型")
        print("  - 年龄分组")
        print("  - 打卡景点数")
        print("  - 消费等级")
        print("  - 满意度等级")
        print("  - 月份、日期")
        
        return self
    
    def get_data(self):
        """获取处理后的数据"""
        return self.processed_data


# ==================== 数据分析 ====================

class DataAnalyzer:
    """数据分析器：负责多维度分析"""
    
    def __init__(self, df):
        self.df = df
        self.analysis_results = {}
        
    def analyze_flow_trend(self):
        """客流趋势分析"""
        print("\n  ▶ 客流趋势分析...")
        
        # 日客流
        daily_flow = self.df.groupby('日期').size().reset_index(name='客流量')
        daily_flow['日期'] = pd.to_datetime(daily_flow['日期'])
        daily_flow = daily_flow.sort_values('日期')
        
        # 周客流
        weekly_flow = self.df.groupby('周几').size()
        weekday_order = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
        weekly_flow = weekly_flow.reindex(weekday_order)
        
        # 月客流
        monthly_flow = self.df.groupby('月份').size()
        
        # 节假日vs工作日
        holiday_comparison = self.df.groupby('日期类型').agg({
            '游客ID': 'count',
            '消费金额': 'mean',
            '满意度评分': 'mean'
        }).rename(columns={'游客ID': '客流量'})
        
        self.analysis_results['flow_trend'] = {
            'daily': daily_flow,
            'weekly': weekly_flow,
            'monthly': monthly_flow,
            'holiday_comparison': holiday_comparison
        }
        
        return self
    
    def analyze_time_distribution(self):
        """入园时段分布分析"""
        print("  ▶ 入园时段分布分析...")
        
        time_distribution = self.df.groupby('入园时段').size()
        
        # 按时段顺序排序
        time_order = [
            "08:00-09:00", "09:00-10:00", "10:00-11:00", "11:00-12:00",
            "12:00-13:00", "13:00-14:00", "14:00-15:00", "15:00-16:00",
            "16:00-17:00", "17:00-18:00"
        ]
        time_distribution = time_distribution.reindex([t for t in time_order if t in time_distribution.index])
        
        # 找出高峰时段
        peak_hour = time_distribution.idxmax()
        peak_count = time_distribution.max()
        
        self.analysis_results['time_distribution'] = {
            'distribution': time_distribution,
            'peak_hour': peak_hour,
            'peak_count': peak_count
        }
        
        return self
    
    def analyze_attraction_heat(self):
        """景点热度分析"""
        print("  ▶ 景点热度分析...")
        
        # 拆分景点打卡数据
        all_attractions = []
        for attractions_str in self.df['景点打卡'].dropna():
            if '|' in str(attractions_str):
                all_attractions.extend(str(attractions_str).split('|'))
            else:
                all_attractions.append(str(attractions_str))
        
        attraction_counts = pd.Series(all_attractions).value_counts()
        
        self.analysis_results['attraction_heat'] = {
            'top_attractions': attraction_counts.head(15),
            'total_visits': len(all_attractions)
        }
        
        return self
    
    def analyze_source_province(self):
        """游客来源省份分析"""
        print("  ▶ 游客来源分析...")
        
        province_stats = self.df.groupby('来源省份').agg({
            '游客ID': 'count',
            '消费金额': 'mean',
            '满意度评分': 'mean'
        }).rename(columns={'游客ID': '游客数'})
        
        province_stats = province_stats.sort_values('游客数', ascending=False)
        
        self.analysis_results['source_province'] = {
            'top_provinces': province_stats.head(15),
            'total_provinces': self.df['来源省份'].nunique()
        }
        
        return self
    
    def analyze_consumption(self):
        """消费分析"""
        print("  ▶ 消费分析...")
        
        # 年龄段消费对比
        age_consumption = self.df.groupby('年龄分组').agg({
            '消费金额': ['mean', 'sum', 'count']
        })
        age_consumption.columns = ['人均消费', '总消费', '人数']
        
        # 省份消费对比（TOP10）
        province_consumption = self.df.groupby('来源省份')['消费金额'].mean().sort_values(ascending=False).head(10)
        
        # 消费与游玩时长相关性
        correlation = self.df['消费金额'].corr(self.df['游玩时长'])
        
        # 消费等级分布
        consumption_level_dist = self.df['消费等级'].value_counts()
        
        self.analysis_results['consumption'] = {
            'age_consumption': age_consumption,
            'province_consumption': province_consumption,
            'correlation': correlation,
            'level_distribution': consumption_level_dist
        }
        
        return self
    
    def analyze_satisfaction(self):
        """满意度分析"""
        print("  ▶ 满意度分析...")
        
        # 满意度分布
        satisfaction_dist = self.df['满意度评分'].value_counts().sort_index()
        satisfaction_level_dist = self.df['满意度等级'].value_counts()
        
        # 高满意度游客特征（>=4.5分）
        high_sat_visitors = self.df[self.df['满意度评分'] >= 4.5]
        high_sat_features = {
            'count': len(high_sat_visitors),
            'avg_duration': high_sat_visitors['游玩时长'].mean(),
            'avg_consumption': high_sat_visitors['消费金额'].mean(),
            'avg_attractions': high_sat_visitors['打卡景点数'].mean(),
            'top_attractions': self._get_top_attractions_for_group(high_sat_visitors)
        }
        
        # 低满意度游客特征（<3分）
        low_sat_visitors = self.df[self.df['满意度评分'] < 3]
        low_sat_features = {
            'count': len(low_sat_visitors),
            'avg_duration': low_sat_visitors['游玩时长'].mean() if len(low_sat_visitors) > 0 else 0,
            'avg_consumption': low_sat_visitors['消费金额'].mean() if len(low_sat_visitors) > 0 else 0,
        }
        
        self.analysis_results['satisfaction'] = {
            'distribution': satisfaction_dist,
            'level_distribution': satisfaction_level_dist,
            'high_sat_features': high_sat_features,
            'low_sat_features': low_sat_features,
            'avg_satisfaction': self.df['满意度评分'].mean()
        }
        
        return self
    
    def _get_top_attractions_for_group(self, group_df):
        """获取指定群体的热门景点"""
        all_attractions = []
        for attractions_str in group_df['景点打卡'].dropna():
            if '|' in str(attractions_str):
                all_attractions.extend(str(attractions_str).split('|'))
            else:
                all_attractions.append(str(attractions_str))
        return pd.Series(all_attractions).value_counts().head(5)
    
    def identify_high_value_visitors(self):
        """识别高价值游客"""
        print("  ▶ 高价值游客识别...")
        
        # 定义高价值游客标准（多维度评分）
        df = self.df.copy()
        
        # 处理缺失值
        df['消费金额'] = df['消费金额'].fillna(0)
        df['游玩时长'] = df['游玩时长'].fillna(0)
        df['满意度评分'] = df['满意度评分'].fillna(3.5)
        df['打卡景点数'] = df['打卡景点数'].fillna(0)
        
        # 消费评分（0-30分）
        df['消费评分'] = pd.cut(df['消费金额'], 
                               bins=[-0.1, 50, 100, 200, 500, float('inf')],
                               labels=[5, 10, 20, 25, 30])
        df['消费评分'] = pd.to_numeric(df['消费评分'], errors='coerce').fillna(5).astype(int)
        
        # 时长评分（0-25分）
        df['时长评分'] = pd.cut(df['游玩时长'],
                               bins=[-0.1, 60, 120, 180, 300, float('inf')],
                               labels=[5, 10, 15, 20, 25])
        df['时长评分'] = pd.to_numeric(df['时长评分'], errors='coerce').fillna(5).astype(int)
        
        # 满意度评分（0-25分）
        df['满意度分值'] = (df['满意度评分'] * 5).fillna(17.5).astype(int)
        
        # 打卡评分（0-20分）
        df['打卡评分'] = df['打卡景点数'].clip(upper=10) * 2
        
        # 综合价值分
        df['价值总分'] = df['消费评分'] + df['时长评分'] + df['满意度分值'] + df['打卡评分']
        
        # 筛选高价值游客（前20%）
        threshold = df['价值总分'].quantile(0.8)
        high_value = df[df['价值总分'] >= threshold].copy()
        
        self.analysis_results['high_value_visitors'] = {
            'data': high_value,
            'threshold': threshold,
            'count': len(high_value),
            'percentage': len(high_value) / len(df) * 100
        }
        
        return self
    
    def run_all_analysis(self):
        """运行所有分析"""
        print("\n" + "="*50)
        print("【4/5】数据分析")
        print("="*50)
        
        self.analyze_flow_trend()
        self.analyze_time_distribution()
        self.analyze_attraction_heat()
        self.analyze_source_province()
        self.analyze_consumption()
        self.analyze_satisfaction()
        self.identify_high_value_visitors()
        
        print("\n✓ 所有分析完成")
        
        return self.analysis_results


# ==================== 可视化 ====================

class Visualizer:
    """可视化器：负责生成图表"""
    
    def __init__(self, analysis_results, output_dir):
        self.results = analysis_results
        self.output_dir = output_dir
        self.chart_files = []
        
        # 确保输出目录存在
        os.makedirs(output_dir, exist_ok=True)
        
        # 设置图表样式
        plt.style.use('seaborn-v0_8-whitegrid')
        self.colors = COLOR_SCHEME
    
    def save_figure(self, filename, fig):
        """保存图表"""
        filepath = os.path.join(self.output_dir, filename)
        fig.savefig(filepath, dpi=150, bbox_inches='tight', 
                   facecolor='white', edgecolor='none')
        plt.close(fig)
        self.chart_files.append(filepath)
        print(f"  ✓ 生成图表: {filename}")
        return filepath
    
    def plot_flow_trend(self):
        """客流趋势折线图"""
        fig, axes = plt.subplots(2, 2, figsize=(18, 14))
        fig.suptitle('景区客流趋势分析', fontsize=18, fontweight='bold', y=0.98)
        
        # 1. 日客流趋势
        ax1 = axes[0, 0]
        daily = self.results['flow_trend']['daily']
        
        # 标记节假日
        holiday_dates = pd.to_datetime(HOLIDAYS)
        daily['is_holiday'] = daily['日期'].isin(holiday_dates)
        
        ax1.plot(daily['日期'], daily['客流量'], color=self.colors['primary'], linewidth=2, label='日客流量')
        
        # 标记节假日点
        holiday_data = daily[daily['is_holiday']]
        if len(holiday_data) > 0:
            ax1.scatter(holiday_data['日期'], holiday_data['客流量'], 
                       color=self.colors['holiday'], s=80, zorder=5, label='节假日', edgecolors='white', linewidth=1)
        
        ax1.set_title('日客流趋势（节假日标注）', fontsize=14, fontweight='bold', pad=15)
        ax1.set_xlabel('日期', fontsize=12)
        ax1.set_ylabel('客流量（人次）', fontsize=12)
        ax1.legend(fontsize=11)
        ax1.tick_params(axis='x', rotation=45, labelsize=10)
        ax1.tick_params(axis='y', labelsize=10)
        ax1.grid(True, alpha=0.3)
        
        # 2. 周客流分布
        ax2 = axes[0, 1]
        weekly = self.results['flow_trend']['weekly']
        colors_week = [self.colors['holiday'] if day in ['周六', '周日'] else self.colors['weekday'] 
                       for day in weekly.index]
        bars = ax2.bar(weekly.index, weekly.values, color=colors_week, edgecolor='white', width=0.6)
        ax2.set_title('周客流分布', fontsize=14, fontweight='bold', pad=15)
        ax2.set_xlabel('星期', fontsize=12)
        ax2.set_ylabel('客流量（人次）', fontsize=12)
        ax2.tick_params(axis='both', labelsize=10)
        
        # 添加数值标签 - 增大间距
        for bar in bars:
            height = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width()/2., height + max(weekly.values)*0.02,
                    f'{int(height)}', ha='center', va='bottom', fontsize=11, fontweight='bold')
        
        # 3. 月客流对比
        ax3 = axes[1, 0]
        monthly = self.results['flow_trend']['monthly']
        bars = ax3.bar(monthly.index, monthly.values, color=self.colors['secondary'], edgecolor='white', width=0.5)
        ax3.set_title('月度客流对比', fontsize=14, fontweight='bold', pad=15)
        ax3.set_xlabel('月份', fontsize=12)
        ax3.set_ylabel('客流量（人次）', fontsize=12)
        ax3.tick_params(axis='both', labelsize=10)
        
        for bar in bars:
            height = bar.get_height()
            ax3.text(bar.get_x() + bar.get_width()/2., height + max(monthly.values)*0.02,
                    f'{int(height)}', ha='center', va='bottom', fontsize=11, fontweight='bold')
        
        # 4. 节假日vs工作日对比
        ax4 = axes[1, 1]
        holiday_comp = self.results['flow_trend']['holiday_comparison']
        x = range(len(holiday_comp))
        width = 0.35
        
        bars1 = ax4.bar([i - width/2 for i in x], holiday_comp['客流量'], width, 
                       label='客流量', color=self.colors['primary'], edgecolor='white')
        ax4_twin = ax4.twinx()
        bars2 = ax4_twin.bar([i + width/2 for i in x], holiday_comp['消费金额'], width,
                            label='人均消费', color=self.colors['accent'], edgecolor='white')
        
        ax4.set_title('节假日vs工作日对比', fontsize=14, fontweight='bold', pad=15)
        ax4.set_xlabel('日期类型', fontsize=12)
        ax4.set_ylabel('客流量（人次）', color=self.colors['primary'], fontsize=12)
        ax4_twin.set_ylabel('人均消费（元）', color=self.colors['accent'], fontsize=12)
        ax4.set_xticks(x)
        ax4.set_xticklabels(holiday_comp.index, fontsize=11)
        ax4.tick_params(axis='y', labelsize=10)
        ax4_twin.tick_params(axis='y', labelsize=10)
        
        # 合并图例
        lines1, labels1 = ax4.get_legend_handles_labels()
        lines2, labels2 = ax4_twin.get_legend_handles_labels()
        ax4.legend(lines1 + lines2, labels1 + labels2, loc='upper right', fontsize=10)
        
        plt.tight_layout(rect=[0, 0, 1, 0.97])
        return self.save_figure('01_客流趋势分析.png', fig)
    
    def plot_time_and_attraction(self):
        """时段分布和景点热度图"""
        fig, axes = plt.subplots(1, 2, figsize=(18, 8))
        fig.suptitle('客流时段分布与景点热度', fontsize=18, fontweight='bold', y=0.98)
        
        # 1. 入园时段分布
        ax1 = axes[0]
        time_dist = self.results['time_distribution']['distribution']
        
        # 使用渐变色
        colors_gradient = plt.cm.YlOrRd(np.linspace(0.3, 0.9, len(time_dist)))
        bars = ax1.barh(time_dist.index, time_dist.values, color=colors_gradient, edgecolor='white', height=0.6)
        
        # 标记高峰
        peak_idx = time_dist.values.argmax()
        bars[peak_idx].set_color(self.colors['success'])
        bars[peak_idx].set_edgecolor('black')
        bars[peak_idx].set_linewidth(2)
        
        ax1.set_title('入园时段分布（红色为高峰）', fontsize=14, fontweight='bold', pad=15)
        ax1.set_xlabel('客流量（人次）', fontsize=12)
        ax1.set_ylabel('时段', fontsize=12)
        ax1.tick_params(axis='both', labelsize=10)
        ax1.grid(True, alpha=0.3, axis='x')
        
        # 添加数值标签 - 增大间距
        max_val = max(time_dist.values)
        for i, (bar, val) in enumerate(zip(bars, time_dist.values)):
            ax1.text(val + max_val*0.02, bar.get_y() + bar.get_height()/2,
                    f'{int(val)}', ha='left', va='center', fontsize=11,
                    fontweight='bold' if i == peak_idx else 'normal')
        
        # 2. 景点热度TOP8
        ax2 = axes[1]
        top_attractions = self.results['attraction_heat']['top_attractions'].head(8)
        
        colors_bar = plt.cm.Spectral(np.linspace(0.2, 0.8, len(top_attractions)))
        bars = ax2.barh(range(len(top_attractions)), top_attractions.values, 
                       color=colors_bar, edgecolor='white', height=0.6)
        
        ax2.set_yticks(range(len(top_attractions)))
        ax2.set_yticklabels(top_attractions.index, fontsize=11)
        ax2.invert_yaxis()
        ax2.set_title('景点热度排行 TOP8', fontsize=14, fontweight='bold', pad=15)
        ax2.set_xlabel('打卡次数', fontsize=12)
        ax2.tick_params(axis='x', labelsize=10)
        ax2.grid(True, alpha=0.3, axis='x')
        
        # 添加数值标签 - 增大间距
        max_attr_val = max(top_attractions.values)
        for bar, val in zip(bars, top_attractions.values):
            ax2.text(val + max_attr_val*0.02, bar.get_y() + bar.get_height()/2,
                    f'{int(val)}', ha='left', va='center', fontsize=11, fontweight='bold')
        
        plt.tight_layout(rect=[0, 0, 1, 0.96])
        return self.save_figure('02_时段与景点热度.png', fig)
    
    def plot_source_province(self):
        """游客来源省份饼图"""
        fig, ax = plt.subplots(figsize=(14, 10))
        
        top_provinces = self.results['source_province']['top_provinces'].head(10)
        
        # 准备数据（TOP10 + 其他）
        values = top_provinces['游客数'].values
        labels = top_provinces.index.tolist()
        
        # 计算其他
        total_visitors = self.results['source_province']['top_provinces']['游客数'].sum()
        other_count = total_visitors - values.sum()
        
        if other_count > 0:
            values = np.append(values, other_count)
            labels.append('其他省份')
        
        # 配色
        colors_pie = plt.cm.Set3(np.linspace(0, 1, len(values)))
        
        # 突出显示TOP3
        explode = [0.05 if i < 3 else 0 for i in range(len(values))]
        
        wedges, texts, autotexts = ax.pie(values, labels=labels, autopct='%1.1f%%',
                                          colors=colors_pie, explode=explode,
                                          shadow=True, startangle=90,
                                          textprops={'fontsize': 11})
        
        # 设置字体大小
        for text in texts:
            text.set_fontsize(12)
        for autotext in autotexts:
            autotext.set_fontsize(11)
            autotext.set_fontweight('bold')
        
        ax.set_title('游客来源省份分布 TOP10', fontsize=18, fontweight='bold', pad=20)
        
        # 添加图例
        ax.legend(wedges, [f'{l} ({v}人)' for l, v in zip(labels, values)],
                 title="省份", loc="center left", bbox_to_anchor=(1, 0, 0.5, 1),
                 fontsize=10, title_fontsize=12)
        
        plt.tight_layout()
        return self.save_figure('03_游客来源分布.png', fig)
    
    def plot_consumption_analysis(self):
        """消费分析图表"""
        fig, axes = plt.subplots(2, 2, figsize=(18, 14))
        fig.suptitle('游客消费行为分析', fontsize=18, fontweight='bold', y=0.98)
        
        # 1. 年龄段人均消费对比
        ax1 = axes[0, 0]
        age_cons = self.results['consumption']['age_consumption']
        age_order = ['18-24岁', '25-34岁', '35-44岁', '45-54岁', '55岁以上']
        age_cons_ordered = age_cons.reindex([a for a in age_order if a in age_cons.index])
        
        bars = ax1.bar(age_cons_ordered.index, age_cons_ordered['人均消费'],
                      color=self.colors['primary'], edgecolor='white', width=0.6)
        ax1.set_title('各年龄段人均消费对比', fontsize=14, fontweight='bold', pad=15)
        ax1.set_xlabel('年龄段', fontsize=12)
        ax1.set_ylabel('人均消费（元）', fontsize=12)
        ax1.tick_params(axis='both', labelsize=10)
        ax1.grid(True, alpha=0.3, axis='y')
        
        max_val = max(age_cons_ordered['人均消费'])
        for bar in bars:
            height = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width()/2., height + max_val*0.02,
                    f'{height:.1f}', ha='center', va='bottom', fontsize=11, fontweight='bold')
        
        # 2. 省份人均消费TOP10
        ax2 = axes[0, 1]
        prov_cons = self.results['consumption']['province_consumption'].head(10)
        
        colors_bar = plt.cm.RdYlGn(np.linspace(0.3, 0.9, len(prov_cons)))
        bars = ax2.barh(range(len(prov_cons)), prov_cons.values, color=colors_bar, height=0.6)
        ax2.set_yticks(range(len(prov_cons)))
        ax2.set_yticklabels(prov_cons.index, fontsize=11)
        ax2.invert_yaxis()
        ax2.set_title('来源省份人均消费 TOP10', fontsize=14, fontweight='bold', pad=15)
        ax2.set_xlabel('人均消费（元）', fontsize=12)
        ax2.tick_params(axis='x', labelsize=10)
        ax2.grid(True, alpha=0.3, axis='x')
        
        max_prov_val = max(prov_cons.values)
        for bar, val in zip(bars, prov_cons.values):
            ax2.text(val + max_prov_val*0.02, bar.get_y() + bar.get_height()/2,
                    f'{val:.1f}', ha='left', va='center', fontsize=11, fontweight='bold')
        
        # 3. 消费与游玩时长散点图
        ax3 = axes[1, 0]
        df_sample = self.results.get('raw_data', pd.DataFrame())
        if len(df_sample) == 0:
            # 如果没有原始数据，创建一个空的
            ax3.text(0.5, 0.5, '数据不可用', ha='center', va='center', transform=ax3.transAxes, fontsize=12)
        else:
            # 按年龄分组配色
            age_colors = {'18-24岁': '#3498db', '25-34岁': '#2ecc71', 
                         '35-44岁': '#f39c12', '45-54岁': '#e74c3c', '55岁以上': '#9b59b6'}
            
            for age_group in age_colors:
                group_data = df_sample[df_sample['年龄分组'] == age_group]
                if len(group_data) > 0:
                    ax3.scatter(group_data['游玩时长'], group_data['消费金额'],
                               c=age_colors[age_group], label=age_group, alpha=0.6, s=40)
            
            ax3.set_xlabel('游玩时长（分钟）', fontsize=12)
            ax3.set_ylabel('消费金额（元）', fontsize=12)
            ax3.set_title('消费与游玩时长相关性（按年龄分组）', fontsize=14, fontweight='bold', pad=15)
            ax3.legend(title='年龄段', loc='upper right', fontsize=10)
            ax3.tick_params(axis='both', labelsize=10)
            ax3.grid(True, alpha=0.3)
            
            # 添加相关系数
            corr = self.results['consumption']['correlation']
            ax3.text(0.05, 0.95, f'相关系数: {corr:.3f}', transform=ax3.transAxes,
                    bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5),
                    verticalalignment='top', fontsize=11)
        
        # 4. 消费等级分布
        ax4 = axes[1, 1]
        level_dist = self.results['consumption']['level_distribution']
        level_order = ['低消费', '中消费', '高消费', '超高消费']
        level_dist_ordered = level_dist.reindex([l for l in level_order if l in level_dist.index])
        
        colors_level = ['#3498db', '#2ecc71', '#f39c12', '#e74c3c']
        wedges, texts, autotexts = ax4.pie(level_dist_ordered.values, 
                                          labels=level_dist_ordered.index,
                                          autopct='%1.1f%%',
                                          colors=colors_level[:len(level_dist_ordered)],
                                          startangle=90,
                                          textprops={'fontsize': 12})
        for autotext in autotexts:
            autotext.set_fontsize(11)
            autotext.set_fontweight('bold')
        ax4.set_title('游客消费等级分布', fontsize=14, fontweight='bold', pad=15)
        
        plt.tight_layout(rect=[0, 0, 1, 0.97])
        return self.save_figure('04_消费行为分析.png', fig)
    
    def plot_satisfaction_analysis(self):
        """满意度分析图表"""
        fig, axes = plt.subplots(2, 2, figsize=(18, 14))
        fig.suptitle('游客满意度分析', fontsize=18, fontweight='bold', y=0.98)
        
        # 1. 满意度评分分布直方图
        ax1 = axes[0, 0]
        sat_dist = self.results['satisfaction']['distribution']
        
        bars = ax1.bar(sat_dist.index, sat_dist.values, 
                      color=self.colors['primary'], edgecolor='white', width=0.5)
        ax1.set_title('满意度评分分布', fontsize=14, fontweight='bold', pad=15)
        ax1.set_xlabel('满意度评分', fontsize=12)
        ax1.set_ylabel('游客数（人次）', fontsize=12)
        ax1.set_xticks(sat_dist.index)
        ax1.tick_params(axis='both', labelsize=10)
        ax1.grid(True, alpha=0.3, axis='y')
        
        max_sat = max(sat_dist.values)
        for bar in bars:
            height = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width()/2., height + max_sat*0.02,
                    f'{int(height)}', ha='center', va='bottom', fontsize=11, fontweight='bold')
        
        # 2. 满意度等级分布
        ax2 = axes[0, 1]
        level_dist = self.results['satisfaction']['level_distribution']
        level_order = ['非常满意', '满意', '一般', '不满意']
        level_dist_ordered = level_dist.reindex([l for l in level_order if l in level_dist.index])
        
        colors_sat = ['#27ae60', '#2ecc71', '#f39c12', '#e74c3c']
        bars = ax2.bar(level_dist_ordered.index, level_dist_ordered.values,
                      color=colors_sat[:len(level_dist_ordered)], edgecolor='white', width=0.6)
        ax2.set_title('满意度等级分布', fontsize=14, fontweight='bold', pad=15)
        ax2.set_xlabel('满意度等级', fontsize=12)
        ax2.set_ylabel('游客数（人次）', fontsize=12)
        ax2.tick_params(axis='both', labelsize=10)
        ax2.grid(True, alpha=0.3, axis='y')
        
        max_level = max(level_dist_ordered.values)
        for bar in bars:
            height = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width()/2., height + max_level*0.02,
                    f'{int(height)}', ha='center', va='bottom', fontsize=11, fontweight='bold')
        
        # 3. 高满意度游客特征
        ax3 = axes[1, 0]
        high_sat = self.results['satisfaction']['high_sat_features']
        
        metrics = ['平均游玩时长\n(分钟)', '人均消费\n(元)', '平均打卡\n景点数']
        values = [high_sat['avg_duration'], high_sat['avg_consumption'], high_sat['avg_attractions']]
        
        # 归一化显示
        values_norm = [v/max(values)*100 for v in values]
        
        bars = ax3.bar(metrics, values_norm, color=[self.colors['primary'], 
                                                     self.colors['accent'], 
                                                     self.colors['secondary']],
                      width=0.5)
        ax3.set_title(f'高满意度游客特征 (N={high_sat["count"]})', fontsize=14, fontweight='bold', pad=15)
        ax3.set_ylabel('相对指标（归一化）', fontsize=12)
        ax3.tick_params(axis='both', labelsize=10)
        ax3.grid(True, alpha=0.3, axis='y')
        
        # 添加实际数值
        for bar, val in zip(bars, values):
            height = bar.get_height()
            ax3.text(bar.get_x() + bar.get_width()/2., height + 5,
                    f'{val:.1f}', ha='center', va='bottom', fontsize=11, fontweight='bold')
        
        # 4. 满意度与消费关系
        ax4 = axes[1, 1]
        
        # 计算各满意度等级的平均消费
        df_sample = self.results.get('raw_data', pd.DataFrame())
        if len(df_sample) > 0:
            sat_consumption = df_sample.groupby('满意度等级')['消费金额'].mean()
            sat_order = ['不满意', '一般', '满意', '非常满意']
            sat_consumption_ordered = sat_consumption.reindex([s for s in sat_order if s in sat_consumption.index])
            
            colors_line = ['#e74c3c', '#f39c12', '#2ecc71', '#27ae60']
            bars = ax4.bar(sat_consumption_ordered.index, sat_consumption_ordered.values,
                          color=colors_line[:len(sat_consumption_ordered)], width=0.6)
            ax4.set_title('各满意度等级人均消费', fontsize=14, fontweight='bold', pad=15)
            ax4.set_xlabel('满意度等级', fontsize=12)
            ax4.set_ylabel('人均消费（元）', fontsize=12)
            ax4.tick_params(axis='both', labelsize=10)
            ax4.grid(True, alpha=0.3, axis='y')
            
            max_cons = max(sat_consumption_ordered.values)
            for bar in bars:
                height = bar.get_height()
                ax4.text(bar.get_x() + bar.get_width()/2., height + max_cons*0.02,
                        f'{height:.1f}', ha='center', va='bottom', fontsize=11, fontweight='bold')
        else:
            ax4.text(0.5, 0.5, '数据不可用', ha='center', va='center', transform=ax4.transAxes, fontsize=12)
        
        plt.tight_layout(rect=[0, 0, 1, 0.97])
        return self.save_figure('05_满意度分析.png', fig)
    
    def generate_all_charts(self, raw_df=None):
        """生成所有图表"""
        print("\n" + "="*50)
        print("【5/5】生成可视化图表")
        print("="*50)
        
        # 保存原始数据供可视化使用
        if raw_df is not None:
            self.results['raw_data'] = raw_df
        
        self.plot_flow_trend()
        self.plot_time_and_attraction()
        self.plot_source_province()
        self.plot_consumption_analysis()
        self.plot_satisfaction_analysis()
        
        print(f"\n✓ 所有图表生成完成，保存在: {self.output_dir}")
        
        return self.chart_files


# ==================== 报告生成 ====================

class ReportGenerator:
    """报告生成器：生成分析总结和运营建议"""
    
    def __init__(self, analysis_results, output_dir):
        self.results = analysis_results
        self.output_dir = output_dir
        
    def generate_summary_report(self):
        """生成分析总结报告（TXT格式）"""
        report_lines = []
        
        report_lines.append("=" * 60)
        report_lines.append("          文旅景区客流分析报告")
        report_lines.append("=" * 60)
        report_lines.append(f"\n生成时间: {datetime.now().strftime('%Y年%m月%d日 %H:%M:%S')}")
        report_lines.append("\n" + "-" * 60)
        report_lines.append("一、数据概览")
        report_lines.append("-" * 60)
        
        # 基础统计
        raw_data = self.results.get('raw_data', pd.DataFrame())
        report_lines.append(f"\n分析样本量: {len(raw_data)} 人次")
        if len(raw_data) > 0:
            report_lines.append(f"分析日期范围: {raw_data['入园日期'].min().strftime('%Y-%m-%d')} 至 {raw_data['入园日期'].max().strftime('%Y-%m-%d')}")
            report_lines.append(f"平均满意度: {raw_data['满意度评分'].mean():.2f} 分")
            report_lines.append(f"平均消费: {raw_data['消费金额'].mean():.2f} 元")
            report_lines.append(f"平均游玩时长: {raw_data['游玩时长'].mean():.1f} 分钟")
        
        # 客流趋势总结
        report_lines.append("\n" + "-" * 60)
        report_lines.append("二、客流趋势分析")
        report_lines.append("-" * 60)
        
        flow_trend = self.results['flow_trend']
        holiday_comp = flow_trend['holiday_comparison']
        
        report_lines.append(f"\n1. 节假日vs工作日对比:")
        for idx, row in holiday_comp.iterrows():
            report_lines.append(f"   - {idx}: 客流量 {int(row['客流量'])} 人次, 人均消费 {row['消费金额']:.2f} 元")
        
        weekly = flow_trend['weekly']
        peak_day = weekly.idxmax()
        report_lines.append(f"\n2. 周内客流分布:")
        report_lines.append(f"   - 最高客流日: {peak_day} ({int(weekly.max())} 人次)")
        report_lines.append(f"   - 最低客流日: {weekly.idxmin()} ({int(weekly.min())} 人次)")
        
        # 时段分析
        report_lines.append("\n" + "-" * 60)
        report_lines.append("三、入园时段分析")
        report_lines.append("-" * 60)
        
        time_dist = self.results['time_distribution']
        report_lines.append(f"\n高峰时段: {time_dist['peak_hour']}")
        report_lines.append(f"高峰客流量: {int(time_dist['peak_count'])} 人次")
        
        # 景点热度
        report_lines.append("\n" + "-" * 60)
        report_lines.append("四、景点热度排行")
        report_lines.append("-" * 60)
        
        top_attractions = self.results['attraction_heat']['top_attractions'].head(8)
        report_lines.append("\nTOP8 热门景点:")
        for i, (attr, count) in enumerate(top_attractions.items(), 1):
            report_lines.append(f"   {i}. {attr}: {count} 次打卡")
        
        # 来源分析
        report_lines.append("\n" + "-" * 60)
        report_lines.append("五、游客来源分析")
        report_lines.append("-" * 60)
        
        top_provinces = self.results['source_province']['top_provinces'].head(5)
        report_lines.append("\nTOP5 来源省份:")
        for i, (prov, row) in enumerate(top_provinces.iterrows(), 1):
            report_lines.append(f"   {i}. {prov}: {int(row['游客数'])} 人, 人均消费 {row['消费金额']:.2f} 元")
        
        # 消费分析
        report_lines.append("\n" + "-" * 60)
        report_lines.append("六、消费行为分析")
        report_lines.append("-" * 60)
        
        consumption = self.results['consumption']
        report_lines.append(f"\n消费与游玩时长相关系数: {consumption['correlation']:.3f}")
        
        age_cons = consumption['age_consumption']
        report_lines.append("\n各年龄段人均消费:")
        for age_group, row in age_cons.iterrows():
            report_lines.append(f"   - {age_group}: {row['人均消费']:.2f} 元 (人数: {int(row['人数'])})")
        
        # 满意度分析
        report_lines.append("\n" + "-" * 60)
        report_lines.append("七、满意度分析")
        report_lines.append("-" * 60)
        
        satisfaction = self.results['satisfaction']
        report_lines.append(f"\n平均满意度评分: {satisfaction['avg_satisfaction']:.2f} 分")
        
        high_sat = satisfaction['high_sat_features']
        report_lines.append(f"\n高满意度游客特征 (评分≥4.5, N={high_sat['count']}):")
        report_lines.append(f"   - 平均游玩时长: {high_sat['avg_duration']:.1f} 分钟")
        report_lines.append(f"   - 人均消费: {high_sat['avg_consumption']:.2f} 元")
        report_lines.append(f"   - 平均打卡景点数: {high_sat['avg_attractions']:.1f} 个")
        
        # 高价值游客
        report_lines.append("\n" + "-" * 60)
        report_lines.append("八、高价值游客识别")
        report_lines.append("-" * 60)
        
        hv = self.results['high_value_visitors']
        report_lines.append(f"\n高价值游客数量: {hv['count']} 人 (占比 {hv['percentage']:.1f}%)")
        report_lines.append(f"筛选阈值: 价值总分 ≥ {hv['threshold']:.0f} 分")
        
        # 保存报告
        report_text = "\n".join(report_lines)
        report_path = os.path.join(self.output_dir, "分析总结报告.txt")
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(report_text)
        
        print(f"✓ 生成分析总结报告: {report_path}")
        
        return report_text
    
    def generate_operation_suggestions(self):
        """生成运营建议"""
        suggestions = []
        
        suggestions.append("=" * 60)
        suggestions.append("          景区运营优化建议")
        suggestions.append("=" * 60)
        suggestions.append(f"\n生成时间: {datetime.now().strftime('%Y年%m月%d日 %H:%M:%S')}")
        
        # 基于时段分析的建议
        time_dist = self.results['time_distribution']
        peak_hour = time_dist['peak_hour']
        
        suggestions.append("\n" + "-" * 60)
        suggestions.append("【客流管理建议】")
        suggestions.append("-" * 60)
        
        suggestions.append(f"\n1. 高峰时段疏导")
        suggestions.append(f"   当前高峰时段为 {peak_hour}，建议:")
        suggestions.append(f"   - 在该时段增派工作人员进行客流引导")
        suggestions.append(f"   - 开放备用入口通道，减少排队时间")
        suggestions.append(f"   - 通过预约系统引导游客选择非高峰时段入园")
        
        # 基于景点热度的建议
        top_attractions = self.results['attraction_heat']['top_attractions']
        hottest = top_attractions.index[0]
        
        suggestions.append(f"\n2. 热门景点管理")
        suggestions.append(f"   {hottest} 是最热门景点，建议:")
        suggestions.append(f"   - 在该景点增设休息区和遮阳设施")
        suggestions.append(f"   - 增加该区域的垃圾桶和清洁频次")
        suggestions.append(f"   - 设置单向游览路线，避免人流对冲")
        
        # 基于来源省份的建议
        province_stats = self.results['source_province']['top_provinces']
        top_province = province_stats.index[0]
        high_consume_provinces = self.results['consumption']['province_consumption'].head(3)
        
        suggestions.append("\n" + "-" * 60)
        suggestions.append("【精准营销建议】")
        suggestions.append("-" * 60)
        
        suggestions.append(f"\n3. 客源地营销")
        suggestions.append(f"   主要客源地为 {top_province}，建议:")
        suggestions.append(f"   - 在 {top_province} 投放精准广告")
        suggestions.append(f"   - 与该省主要旅行社建立合作关系")
        
        if len(high_consume_provinces) > 0:
            high_prov = high_consume_provinces.index[0]
            suggestions.append(f"\n4. 高消费客群开发")
            suggestions.append(f"   {high_prov} 游客人均消费最高，建议:")
            suggestions.append(f"   - 针对该省游客推出高端文创产品")
            suggestions.append(f"   - 设计VIP专属游览路线和服务")
            suggestions.append(f"   - 提供定制化旅游套餐")
        
        # 基于消费分析的建议
        age_cons = self.results['consumption']['age_consumption']
        highest_age_group = age_cons['人均消费'].idxmax()
        
        suggestions.append(f"\n5. 年龄段产品策略")
        suggestions.append(f"   {highest_age_group} 群体消费能力最强，建议:")
        suggestions.append(f"   - 针对该群体设计主题活动和体验项目")
        suggestions.append(f"   - 开发适合该年龄段的特色商品")
        suggestions.append(f"   - 提供该群体偏好的餐饮和休息服务")
        
        # 基于满意度的建议
        satisfaction = self.results['satisfaction']
        avg_sat = satisfaction['avg_satisfaction']
        
        suggestions.append("\n" + "-" * 60)
        suggestions.append("【服务提升建议】")
        suggestions.append("-" * 60)
        
        if avg_sat < 4.0:
            suggestions.append(f"\n6. 满意度提升（当前平均 {avg_sat:.2f} 分）")
            suggestions.append(f"   整体满意度有待提升，建议:")
            suggestions.append(f"   - 加强员工服务培训，提升服务意识")
            suggestions.append(f"   - 优化景区标识系统，方便游客导航")
            suggestions.append(f"   - 增加休息座椅和遮阳避雨设施")
        else:
            suggestions.append(f"\n6. 保持优质服务（当前平均 {avg_sat:.2f} 分）")
            suggestions.append(f"   满意度较高，建议继续保持:")
            suggestions.append(f"   - 总结高满意度游客的共同特征")
            suggestions.append(f"   - 将这些成功经验推广到全景区")
        
        high_sat = satisfaction['high_sat_features']
        suggestions.append(f"\n7. 高满意度游客维护")
        suggestions.append(f"   高满意度游客平均游玩 {high_sat['avg_duration']:.0f} 分钟")
        suggestions.append(f"   人均消费 {high_sat['avg_consumption']:.2f} 元，建议:")
        suggestions.append(f"   - 建立会员体系，提供积分和优惠")
        suggestions.append(f"   - 定期推送景区活动和新品信息")
        suggestions.append(f"   - 邀请成为景区体验官或推荐官")
        
        # 节假日建议
        holiday_comp = self.results['flow_trend']['holiday_comparison']
        if '节假日' in holiday_comp.index and '工作日' in holiday_comp.index:
            holiday_flow = holiday_comp.loc['节假日', '客流量']
            weekday_flow = holiday_comp.loc['工作日', '客流量']
            
            if holiday_flow > weekday_flow * 1.5:
                suggestions.append("\n" + "-" * 60)
                suggestions.append("【节假日专项建议】")
                suggestions.append("-" * 60)
                suggestions.append(f"\n8. 节假日大客流应对")
                suggestions.append(f"   节假日客流是工作日的 {holiday_flow/weekday_flow:.1f} 倍，建议:")
                suggestions.append(f"   - 提前制定节假日应急预案")
                suggestions.append(f"   - 增加临时工作人员和志愿者")
                suggestions.append(f"   - 与交通部门协调，增加公共交通运力")
                suggestions.append(f"   - 实施预约限流措施，保障游览体验")
        
        suggestions.append("\n" + "=" * 60)
        suggestions.append("建议执行优先级:")
        suggestions.append("  高优先级: 高峰疏导、热门景点管理")
        suggestions.append("  中优先级: 精准营销、年龄段产品")
        suggestions.append("  持续优化: 服务提升、会员维护")
        suggestions.append("=" * 60)
        
        # 保存建议
        suggestion_text = "\n".join(suggestions)
        suggestion_path = os.path.join(self.output_dir, "运营优化建议.txt")
        with open(suggestion_path, 'w', encoding='utf-8') as f:
            f.write(suggestion_text)
        
        print(f"✓ 生成运营优化建议: {suggestion_path}")
        
        return suggestion_text
    
    def export_high_value_visitors(self):
        """导出高价值游客数据"""
        hv_data = self.results['high_value_visitors']['data']
        
        # 选择关键字段导出
        export_columns = ['游客ID', '入园日期', '性别', '年龄', '年龄分组',
                         '来源省份', '游玩时长', '消费金额', '打卡景点数',
                         '满意度评分', '价值总分']
        
        export_df = hv_data[export_columns].copy()
        
        # 保存为Excel
        excel_path = os.path.join(self.output_dir, "高价值游客数据.xlsx")
        export_df.to_excel(excel_path, index=False, sheet_name='高价值游客')
        
        print(f"✓ 导出高价值游客数据: {excel_path}")
        print(f"  共 {len(export_df)} 条记录")
        
        return excel_path
    
    def generate_all_reports(self):
        """生成所有报告"""
        print("\n" + "="*50)
        print("【报告生成】")
        print("="*50)
        
        self.generate_summary_report()
        self.generate_operation_suggestions()
        self.export_high_value_visitors()
        
        print("\n✓ 所有报告生成完成")


# ==================== 主程序 ====================

def main():
    """主函数"""
    print("\n" + "="*60)
    print("    文旅景区客流分析系统 v1.0")
    print("="*60)
    
    # 设置中文字体
    setup_chinese_font()
    
    # 获取脚本所在目录
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)
    
    # 构建完整路径
    data_file = os.path.join(script_dir, DATA_FILE_PATH)
    output_dir = os.path.join(script_dir, OUTPUT_DIR)
    
    try:
        # 1. 数据处理
        processor = DataProcessor(data_file)
        processor.load_data().validate_and_clean().transform_data()
        processed_df = processor.get_data()
        
        # 2. 数据分析
        analyzer = DataAnalyzer(processed_df)
        analysis_results = analyzer.run_all_analysis()
        analysis_results['raw_data'] = processed_df  # 保存原始数据供可视化使用
        
        # 3. 可视化
        visualizer = Visualizer(analysis_results, output_dir)
        visualizer.generate_all_charts(processed_df)
        
        # 4. 报告生成
        report_gen = ReportGenerator(analysis_results, output_dir)
        report_gen.generate_all_reports()
        
        # 完成提示
        print("\n" + "="*60)
        print("✓ 分析完成！所有输出文件已保存至:")
        print(f"   {output_dir}")
        print("\n输出文件列表:")
        for file in os.listdir(output_dir):
            file_path = os.path.join(output_dir, file)
            size = os.path.getsize(file_path)
            print(f"   - {file} ({size/1024:.1f} KB)")
        print("="*60)
        
    except FileNotFoundError as e:
        print(f"\n✗ 错误: {e}")
        print("\n提示: 请检查 DATA_FILE_PATH 配置是否正确")
        print(f"当前配置路径: {DATA_FILE_PATH}")
        print("\n如需生成示例数据，请运行: python generate_sample_data.py")
        sys.exit(1)
        
    except Exception as e:
        print(f"\n✗ 分析过程中出现错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
