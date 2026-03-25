# -*- coding: utf-8 -*-
"""
文旅景区客流分析脚本
功能：景区客流数据分析和可视化，输出运营优化建议
作者：景区运营分析系统
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from datetime import datetime
import os
import warnings
import re

warnings.filterwarnings('ignore')

plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.dpi'] = 150
plt.rcParams['savefig.dpi'] = 150
plt.rcParams['figure.figsize'] = (12, 6)

HOLIDAYS_2024 = [
    '2024-01-01', '2024-02-10', '2024-02-11', '2024-02-12', '2024-02-13',
    '2024-02-14', '2024-02-15', '2024-02-16', '2024-02-17', '2024-04-04',
    '2024-04-05', '2024-04-06', '2024-05-01', '2024-05-02', '2024-05-03',
    '2024-05-04', '2024-05-05', '2024-06-08', '2024-06-09', '2024-06-10',
    '2024-09-15', '2024-09-16', '2024-09-17', '2024-10-01', '2024-10-02',
    '2024-10-03', '2024-10-04', '2024-10-05', '2024-10-06', '2024-10-07'
]

REQUIRED_COLUMNS = ['游客ID', '入园日期', '入园时段', '性别', '年龄', '来源省份', 
                    '游玩时长', '消费金额', '景点打卡', '满意度评分']

AGE_GROUPS = {
    '青年(18-30岁)': (18, 30),
    '中青年(31-40岁)': (31, 40),
    '中年(41-50岁)': (41, 50),
    '中老年(51-60岁)': (51, 60),
    '老年(60岁以上)': (61, 120)
}

SCENIC_COLORS = {
    'primary': '#2E86AB',
    'secondary': '#A23B72',
    'accent': '#F18F01',
    'success': '#C73E1D',
    'info': '#3B1F2B',
    'light': '#95B8D1',
    'dark': '#1A535C'
}

COLOR_PALETTE = ['#2E86AB', '#A23B72', '#F18F01', '#C73E1D', '#3B1F2B', 
                 '#95B8D1', '#1A535C', '#4ECDC4', '#FF6B6B', '#45B7D1']


class ScenicSpotAnalyzer:
    """景区客流分析器"""
    
    def __init__(self, data_path, output_dir='output'):
        self.data_path = data_path
        self.output_dir = output_dir
        self.df = None
        self.df_clean = None
        self.analysis_results = {}
        self.suggestions = []
        
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
    
    def load_data(self):
        """加载数据文件"""
        print("=" * 60)
        print("【步骤1】加载数据文件")
        print("=" * 60)
        
        try:
            if self.data_path.endswith('.csv'):
                self.df = pd.read_csv(self.data_path, encoding='utf-8')
            elif self.data_path.endswith(('.xlsx', '.xls')):
                self.df = pd.read_excel(self.data_path)
            else:
                raise ValueError("不支持的文件格式，请使用CSV或Excel文件")
            
            print(f"✓ 成功加载数据文件: {self.data_path}")
            print(f"✓ 原始数据行数: {len(self.df)}")
            print(f"✓ 原始数据列数: {len(self.df.columns)}")
            
            missing_cols = [col for col in REQUIRED_COLUMNS if col not in self.df.columns]
            if missing_cols:
                print(f"⚠ 警告: 缺少以下列: {missing_cols}")
            
            return True
            
        except FileNotFoundError:
            print(f"✗ 错误: 找不到文件 {self.data_path}")
            return False
        except Exception as e:
            print(f"✗ 加载数据时出错: {str(e)}")
            return False
    
    def process_data(self):
        """数据处理和清洗"""
        print("\n" + "=" * 60)
        print("【步骤2】数据处理与清洗")
        print("=" * 60)
        
        if self.df is None:
            print("✗ 错误: 请先加载数据")
            return False
        
        self.df_clean = self.df.copy()
        
        initial_count = len(self.df_clean)
        
        for col in REQUIRED_COLUMNS:
            if col in self.df_clean.columns:
                null_count = self.df_clean[col].isnull().sum()
                if null_count > 0:
                    print(f"  - 列 '{col}' 有 {null_count} 个缺失值")
        
        if '入园日期' in self.df_clean.columns:
            try:
                self.df_clean['入园日期'] = pd.to_datetime(self.df_clean['入园日期'], errors='coerce')
                self.df_clean['年份'] = self.df_clean['入园日期'].dt.year
                self.df_clean['月份'] = self.df_clean['入园日期'].dt.month
                self.df_clean['日'] = self.df_clean['入园日期'].dt.day
                self.df_clean['周几'] = self.df_clean['入园日期'].dt.dayofweek
                self.df_clean['周几名称'] = self.df_clean['入园日期'].dt.day_name()
                
                weekday_map = {
                    'Monday': '周一', 'Tuesday': '周二', 'Wednesday': '周三',
                    'Thursday': '周四', 'Friday': '周五', 'Saturday': '周六', 'Sunday': '周日'
                }
                self.df_clean['周几名称'] = self.df_clean['周几名称'].map(weekday_map)
                
                self.df_clean['日期字符串'] = self.df_clean['入园日期'].dt.strftime('%Y-%m-%d')
                self.df_clean['是否节假日'] = self.df_clean['日期字符串'].apply(
                    lambda x: '节假日' if x in HOLIDAYS_2024 else '工作日'
                )
                print("✓ 完成入园日期拆分（周几/是否节假日）")
            except Exception as e:
                print(f"⚠ 日期处理出错: {str(e)}")
        
        if '年龄' in self.df_clean.columns:
            try:
                self.df_clean['年龄'] = pd.to_numeric(self.df_clean['年龄'], errors='coerce')
                
                def get_age_group(age):
                    if pd.isna(age):
                        return '未知'
                    for group, (low, high) in AGE_GROUPS.items():
                        if low <= age <= high:
                            return group
                    return '未知'
                
                self.df_clean['年龄分组'] = self.df_clean['年龄'].apply(get_age_group)
                print("✓ 完成年龄分组")
            except Exception as e:
                print(f"⚠ 年龄分组出错: {str(e)}")
        
        if '景点打卡' in self.df_clean.columns:
            try:
                all_spots = set()
                for spots in self.df_clean['景点打卡'].dropna():
                    spot_list = [s.strip() for s in str(spots).split('|') if s.strip()]
                    all_spots.update(spot_list)
                
                for spot in all_spots:
                    self.df_clean[f'打卡_{spot}'] = self.df_clean['景点打卡'].apply(
                        lambda x: 1 if pd.notna(x) and spot in str(x) else 0
                    )
                
                self.df_clean['打卡景点数'] = self.df_clean['景点打卡'].apply(
                    lambda x: len([s for s in str(x).split('|') if s.strip()]) if pd.notna(x) else 0
                )
                print(f"✓ 完成景点打卡字段拆分，共识别 {len(all_spots)} 个景点")
            except Exception as e:
                print(f"⚠ 景点打卡处理出错: {str(e)}")
        
        if '游玩时长' in self.df_clean.columns:
            try:
                self.df_clean['游玩时长'] = pd.to_numeric(self.df_clean['游玩时长'], errors='coerce')
                invalid_duration = (self.df_clean['游玩时长'] < 10).sum()
                if invalid_duration > 0:
                    print(f"  - 发现 {invalid_duration} 条游玩时长<10分钟的无效数据")
                self.df_clean = self.df_clean[
                    (self.df_clean['游玩时长'] >= 10) | (self.df_clean['游玩时长'].isna())
                ]
            except Exception as e:
                print(f"⚠ 游玩时长处理出错: {str(e)}")
        
        if '消费金额' in self.df_clean.columns:
            try:
                self.df_clean['消费金额'] = pd.to_numeric(self.df_clean['消费金额'], errors='coerce')
                negative_count = (self.df_clean['消费金额'] < 0).sum()
                if negative_count > 0:
                    print(f"  - 发现 {negative_count} 条消费金额<0的数据，已置为0")
                    self.df_clean.loc[self.df_clean['消费金额'] < 0, '消费金额'] = 0
            except Exception as e:
                print(f"⚠ 消费金额处理出错: {str(e)}")
        
        if '满意度评分' in self.df_clean.columns:
            try:
                self.df_clean['满意度评分'] = pd.to_numeric(self.df_clean['满意度评分'], errors='coerce')
                self.df_clean['满意度评分'] = self.df_clean['满意度评分'].clip(0, 5)
            except Exception as e:
                print(f"⚠ 满意度评分处理出错: {str(e)}")
        
        final_count = len(self.df_clean)
        removed_count = initial_count - final_count
        print(f"\n✓ 数据清洗完成")
        print(f"  - 清洗前: {initial_count} 条记录")
        print(f"  - 清洗后: {final_count} 条记录")
        print(f"  - 移除: {removed_count} 条无效记录")
        
        return True
    
    def analyze_trends(self):
        """客流趋势分析"""
        print("\n" + "=" * 60)
        print("【步骤3】客流趋势分析")
        print("=" * 60)
        
        if self.df_clean is None or len(self.df_clean) == 0:
            print("✗ 错误: 没有有效数据可供分析")
            return
        
        if '入园日期' in self.df_clean.columns:
            daily_trend = self.df_clean.groupby('日期字符串').size().reset_index(name='客流数')
            daily_trend['日期'] = pd.to_datetime(daily_trend['日期字符串'])
            daily_trend = daily_trend.sort_values('日期')
            self.analysis_results['日客流趋势'] = daily_trend
            print(f"✓ 日客流趋势: 共 {len(daily_trend)} 天数据")
        
        if '周几名称' in self.df_clean.columns:
            weekday_order = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
            weekly_trend = self.df_clean.groupby('周几名称').size().reindex(weekday_order)
            self.analysis_results['周客流分布'] = weekly_trend
            print(f"✓ 周客流分布: {weekly_trend.to_dict()}")
        
        if '月份' in self.df_clean.columns:
            monthly_trend = self.df_clean.groupby('月份').size()
            self.analysis_results['月客流趋势'] = monthly_trend
            print(f"✓ 月客流趋势: {monthly_trend.to_dict()}")
        
        if '是否节假日' in self.df_clean.columns:
            holiday_comparison = self.df_clean.groupby('是否节假日').agg({
                '游客ID': 'count',
                '消费金额': 'mean',
                '游玩时长': 'mean',
                '满意度评分': 'mean'
            }).round(2)
            holiday_comparison.columns = ['客流数', '人均消费', '平均游玩时长', '平均满意度']
            self.analysis_results['节假日对比'] = holiday_comparison
            print(f"✓ 节假日vs工作日对比:\n{holiday_comparison}")
    
    def analyze_distribution(self):
        """客流分布分析"""
        print("\n" + "=" * 60)
        print("【步骤4】客流分布分析")
        print("=" * 60)
        
        if self.df_clean is None or len(self.df_clean) == 0:
            return
        
        if '入园时段' in self.df_clean.columns:
            time_distribution = self.df_clean.groupby('入园时段').size().sort_values(ascending=False)
            self.analysis_results['时段分布'] = time_distribution
            peak_period = time_distribution.idxmax()
            peak_count = time_distribution.max()
            print(f"✓ 入园时段高峰: {peak_period} ({peak_count}人)")
            print(f"  时段分布: {time_distribution.to_dict()}")
        
        spot_columns = [col for col in self.df_clean.columns if col.startswith('打卡_')]
        if spot_columns:
            spot_popularity = {}
            for col in spot_columns:
                spot_name = col.replace('打卡_', '')
                spot_popularity[spot_name] = self.df_clean[col].sum()
            
            spot_ranking = pd.Series(spot_popularity).sort_values(ascending=False)
            self.analysis_results['景点热度'] = spot_ranking
            print(f"✓ 景点热度排行(TOP5):")
            for i, (spot, count) in enumerate(spot_ranking.head(5).items(), 1):
                print(f"    {i}. {spot}: {count}次打卡")
        
        if '来源省份' in self.df_clean.columns:
            province_distribution = self.df_clean.groupby('来源省份').size().sort_values(ascending=False)
            self.analysis_results['省份分布'] = province_distribution
            print(f"✓ 游客来源省份TOP10:")
            for i, (province, count) in enumerate(province_distribution.head(10).items(), 1):
                print(f"    {i}. {province}: {count}人")
    
    def analyze_consumption(self):
        """消费分析"""
        print("\n" + "=" * 60)
        print("【步骤5】消费分析")
        print("=" * 60)
        
        if self.df_clean is None or len(self.df_clean) == 0:
            return
        
        if '年龄分组' in self.df_clean.columns and '消费金额' in self.df_clean.columns:
            age_consumption = self.df_clean.groupby('年龄分组').agg({
                '消费金额': ['mean', 'sum', 'count']
            }).round(2)
            age_consumption.columns = ['人均消费', '总消费', '游客数']
            age_consumption = age_consumption.sort_values('人均消费', ascending=False)
            self.analysis_results['年龄消费分析'] = age_consumption
            print(f"✓ 年龄段消费分析:\n{age_consumption}")
        
        if '来源省份' in self.df_clean.columns and '消费金额' in self.df_clean.columns:
            province_consumption = self.df_clean.groupby('来源省份').agg({
                '消费金额': ['mean', 'sum', 'count']
            }).round(2)
            province_consumption.columns = ['人均消费', '总消费', '游客数']
            province_consumption = province_consumption.sort_values('人均消费', ascending=False)
            self.analysis_results['省份消费分析'] = province_consumption
            print(f"✓ 省份消费分析(TOP5):\n{province_consumption.head(5)}")
        
        if '游玩时长' in self.df_clean.columns and '消费金额' in self.df_clean.columns:
            valid_data = self.df_clean.dropna(subset=['游玩时长', '消费金额'])
            if len(valid_data) > 0:
                correlation = valid_data['游玩时长'].corr(valid_data['消费金额'])
                self.analysis_results['消费时长相关性'] = correlation
                print(f"✓ 消费与游玩时长相关系数: {correlation:.3f}")
    
    def analyze_experience(self):
        """体验分析"""
        print("\n" + "=" * 60)
        print("【步骤6】体验分析")
        print("=" * 60)
        
        if self.df_clean is None or len(self.df_clean) == 0:
            return
        
        if '满意度评分' in self.df_clean.columns:
            satisfaction_dist = self.df_clean['满意度评分'].value_counts().sort_index()
            self.analysis_results['满意度分布'] = satisfaction_dist
            
            avg_satisfaction = self.df_clean['满意度评分'].mean()
            print(f"✓ 平均满意度评分: {avg_satisfaction:.2f}")
            print(f"  满意度分布: {satisfaction_dist.to_dict()}")
        
        if '满意度评分' in self.df_clean.columns:
            high_satisfaction_threshold = 4.5
            high_satisfaction_visitors = self.df_clean[
                self.df_clean['满意度评分'] >= high_satisfaction_threshold
            ]
            
            if len(high_satisfaction_visitors) > 0:
                high_sat_features = {
                    '人数': len(high_satisfaction_visitors),
                    '平均游玩时长': high_satisfaction_visitors['游玩时长'].mean(),
                    '平均消费': high_satisfaction_visitors['消费金额'].mean(),
                    '平均打卡景点数': high_satisfaction_visitors['打卡景点数'].mean()
                }
                
                spot_columns = [col for col in self.df_clean.columns if col.startswith('打卡_')]
                if spot_columns:
                    spot_preference = {}
                    for col in spot_columns:
                        spot_name = col.replace('打卡_', '')
                        preference_rate = high_satisfaction_visitors[col].mean()
                        spot_preference[spot_name] = preference_rate
                    high_sat_features['偏好景点'] = sorted(
                        spot_preference.items(), key=lambda x: x[1], reverse=True
                    )[:3]
                
                self.analysis_results['高满意度游客特征'] = high_sat_features
                print(f"✓ 高满意度游客(≥{high_satisfaction_threshold}分)特征:")
                print(f"    - 人数: {high_sat_features['人数']}人")
                print(f"    - 平均游玩时长: {high_sat_features['平均游玩时长']:.1f}分钟")
                print(f"    - 平均消费: {high_sat_features['平均消费']:.1f}元")
                print(f"    - 平均打卡景点数: {high_sat_features['平均打卡景点数']:.1f}个")
    
    def generate_visualizations(self):
        """生成可视化图表"""
        print("\n" + "=" * 60)
        print("【步骤7】生成可视化图表")
        print("=" * 60)
        
        if self.df_clean is None or len(self.df_clean) == 0:
            print("✗ 错误: 没有有效数据可供可视化")
            return
        
        self._plot_daily_trend()
        self._plot_spot_popularity()
        self._plot_province_distribution()
        self._plot_consumption_duration()
        self._plot_satisfaction_distribution()
        
        print(f"\n✓ 所有图表已保存至: {self.output_dir}/")
    
    def _plot_daily_trend(self):
        """客流趋势折线图"""
        if '日客流趋势' not in self.analysis_results:
            return
        
        daily_trend = self.analysis_results['日客流趋势']
        
        fig, ax = plt.subplots(figsize=(14, 6))
        
        ax.plot(daily_trend['日期'], daily_trend['客流数'], 
                color=SCENIC_COLORS['primary'], linewidth=2, marker='o', markersize=4)
        
        if '日期字符串' in self.df_clean.columns:
            holiday_dates = daily_trend[
                daily_trend['日期字符串'].isin(HOLIDAYS_2024)
            ]
            if len(holiday_dates) > 0:
                ax.scatter(holiday_dates['日期'], holiday_dates['客流数'], 
                          color=SCENIC_COLORS['accent'], s=100, zorder=5, 
                          label='节假日', marker='^')
        
        ax.set_xlabel('日期', fontsize=12)
        ax.set_ylabel('客流数（人）', fontsize=12)
        ax.set_title('景区日客流趋势图', fontsize=14, fontweight='bold')
        ax.grid(True, alpha=0.3)
        ax.legend(loc='upper right')
        
        plt.xticks(rotation=45)
        plt.tight_layout()
        
        save_path = os.path.join(self.output_dir, '01_客流趋势折线图.png')
        plt.savefig(save_path, bbox_inches='tight', facecolor='white')
        plt.close()
        print(f"  ✓ 保存: {save_path}")
    
    def _plot_spot_popularity(self):
        """景点热度柱状图"""
        if '景点热度' not in self.analysis_results:
            return
        
        spot_ranking = self.analysis_results['景点热度'].head(8)
        
        fig, ax = plt.subplots(figsize=(10, 6))
        
        bars = ax.bar(range(len(spot_ranking)), spot_ranking.values, 
                      color=COLOR_PALETTE[:len(spot_ranking)])
        
        ax.set_xlabel('景点名称', fontsize=12)
        ax.set_ylabel('打卡次数', fontsize=12)
        ax.set_title('景区景点热度排行（TOP8）', fontsize=14, fontweight='bold')
        ax.set_xticks(range(len(spot_ranking)))
        ax.set_xticklabels(spot_ranking.index, rotation=30, ha='right')
        
        for i, (bar, value) in enumerate(zip(bars, spot_ranking.values)):
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 5, 
                   str(int(value)), ha='center', va='bottom', fontsize=10)
        
        ax.grid(True, alpha=0.3, axis='y')
        plt.tight_layout()
        
        save_path = os.path.join(self.output_dir, '02_景点热度柱状图.png')
        plt.savefig(save_path, bbox_inches='tight', facecolor='white')
        plt.close()
        print(f"  ✓ 保存: {save_path}")
    
    def _plot_province_distribution(self):
        """游客来源省份饼图"""
        if '省份分布' not in self.analysis_results:
            return
        
        province_dist = self.analysis_results['省份分布']
        top10 = province_dist.head(10)
        others = province_dist[10:].sum()
        
        if others > 0:
            top10_with_others = pd.concat([top10, pd.Series({'其他': others})])
        else:
            top10_with_others = top10
        
        fig, ax = plt.subplots(figsize=(10, 8))
        
        colors = COLOR_PALETTE[:len(top10_with_others)]
        
        wedges, texts, autotexts = ax.pie(
            top10_with_others.values, 
            labels=top10_with_others.index,
            autopct='%1.1f%%',
            colors=colors,
            startangle=90,
            explode=[0.02] * len(top10_with_others)
        )
        
        for autotext in autotexts:
            autotext.set_fontsize(9)
        
        ax.set_title('游客来源省份分布（TOP10）', fontsize=14, fontweight='bold')
        
        plt.tight_layout()
        
        save_path = os.path.join(self.output_dir, '03_游客来源省份饼图.png')
        plt.savefig(save_path, bbox_inches='tight', facecolor='white')
        plt.close()
        print(f"  ✓ 保存: {save_path}")
    
    def _plot_consumption_duration(self):
        """消费-游玩时长散点图"""
        if '游玩时长' not in self.df_clean.columns or '消费金额' not in self.df_clean.columns:
            return
        
        valid_data = self.df_clean.dropna(subset=['游玩时长', '消费金额', '年龄分组'])
        
        if len(valid_data) == 0:
            return
        
        fig, ax = plt.subplots(figsize=(10, 6))
        
        age_groups_list = valid_data['年龄分组'].unique()
        color_map = {group: COLOR_PALETTE[i % len(COLOR_PALETTE)] 
                     for i, group in enumerate(age_groups_list)}
        
        for group in age_groups_list:
            group_data = valid_data[valid_data['年龄分组'] == group]
            ax.scatter(group_data['游玩时长'], group_data['消费金额'], 
                      c=color_map[group], label=group, alpha=0.6, s=50)
        
        ax.set_xlabel('游玩时长（分钟）', fontsize=12)
        ax.set_ylabel('消费金额（元）', fontsize=12)
        ax.set_title('消费金额与游玩时长关系（按年龄分组）', fontsize=14, fontweight='bold')
        ax.legend(title='年龄分组', loc='upper left')
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        save_path = os.path.join(self.output_dir, '04_消费游玩时长散点图.png')
        plt.savefig(save_path, bbox_inches='tight', facecolor='white')
        plt.close()
        print(f"  ✓ 保存: {save_path}")
    
    def _plot_satisfaction_distribution(self):
        """满意度评分分布直方图"""
        if '满意度评分' not in self.df_clean.columns:
            return
        
        satisfaction_data = self.df_clean['满意度评分'].dropna()
        
        if len(satisfaction_data) == 0:
            return
        
        fig, ax = plt.subplots(figsize=(10, 6))
        
        bins = [i * 0.5 for i in range(0, 11)]
        n, bins_edges, patches = ax.hist(satisfaction_data, bins=bins, 
                                          color=SCENIC_COLORS['primary'], 
                                          edgecolor='white', alpha=0.8)
        
        for i, patch in enumerate(patches):
            if bins_edges[i] >= 4.0:
                patch.set_facecolor(SCENIC_COLORS['accent'])
            elif bins_edges[i] >= 3.0:
                patch.set_facecolor(SCENIC_COLORS['secondary'])
        
        ax.set_xlabel('满意度评分', fontsize=12)
        ax.set_ylabel('游客数量', fontsize=12)
        ax.set_title('游客满意度评分分布', fontsize=14, fontweight='bold')
        ax.grid(True, alpha=0.3, axis='y')
        
        avg_sat = satisfaction_data.mean()
        ax.axvline(avg_sat, color=SCENIC_COLORS['success'], linestyle='--', 
                   linewidth=2, label=f'平均分: {avg_sat:.2f}')
        ax.legend()
        
        plt.tight_layout()
        
        save_path = os.path.join(self.output_dir, '05_满意度分布直方图.png')
        plt.savefig(save_path, bbox_inches='tight', facecolor='white')
        plt.close()
        print(f"  ✓ 保存: {save_path}")
    
    def generate_suggestions(self):
        """生成运营建议"""
        print("\n" + "=" * 60)
        print("【步骤8】生成运营建议")
        print("=" * 60)
        
        self.suggestions = []
        
        if '时段分布' in self.analysis_results:
            time_dist = self.analysis_results['时段分布']
            peak_time = time_dist.idxmax()
            peak_count = time_dist.max()
            total = time_dist.sum()
            peak_ratio = peak_count / total * 100
            
            if peak_ratio > 30:
                self.suggestions.append(
                    f"【客流疏导建议】{peak_time}时段客流占比{peak_ratio:.1f}%，"
                    f"存在过载风险。建议：①增设引导人员分流游客；②开放备用入口；"
                    f"③推出错峰优惠吸引游客在其他时段入园。"
                )
        
        if '景点热度' in self.analysis_results:
            spot_ranking = self.analysis_results['景点热度']
            if len(spot_ranking) >= 2:
                top_spot = spot_ranking.index[0]
                top_count = spot_ranking.iloc[0]
                bottom_spot = spot_ranking.index[-1]
                bottom_count = spot_ranking.iloc[-1]
                
                if top_count > bottom_count * 3:
                    self.suggestions.append(
                        f"【景点优化建议】'{top_spot}'热度最高({top_count}次打卡)，"
                        f"而'{bottom_spot}'热度较低({bottom_count}次)。建议："
                        f"①在热门景点增设休息区和拍照点；②设计游览路线引导游客前往冷门景点；"
                        f"③在冷门景点增加互动体验项目。"
                    )
        
        if '省份消费分析' in self.analysis_results:
            province_consumption = self.analysis_results['省份消费分析']
            if len(province_consumption) >= 3:
                top_province = province_consumption.index[0]
                top_avg = province_consumption.iloc[0]['人均消费']
                overall_avg = self.df_clean['消费金额'].mean()
                
                if top_avg > overall_avg * 1.2:
                    self.suggestions.append(
                        f"【营销策略建议】{top_province}游客人均消费{top_avg:.0f}元，"
                        f"高于平均水平{top_avg/overall_avg*100-100:.1f}%。建议："
                        f"①针对该地区游客推出定制文创产品；②加强该地区旅游推广；"
                        f"③与该地区旅行社建立合作关系。"
                    )
        
        if '高满意度游客特征' in self.analysis_results:
            high_sat = self.analysis_results['高满意度游客特征']
            avg_duration = high_sat['平均游玩时长']
            avg_spots = high_sat['平均打卡景点数']
            
            overall_avg_duration = self.df_clean['游玩时长'].mean()
            overall_avg_spots = self.df_clean['打卡景点数'].mean()
            
            if avg_duration > overall_avg_duration * 1.1:
                self.suggestions.append(
                    f"【体验提升建议】高满意度游客平均游玩时长{avg_duration:.0f}分钟，"
                    f"打卡{avg_spots:.1f}个景点。建议：①优化游览路线，延长游客停留时间；"
                    f"②增加景点间的互动体验；③设置打卡奖励机制，鼓励游客游览更多景点。"
                )
        
        if '节假日对比' in self.analysis_results:
            holiday_data = self.analysis_results['节假日对比']
            if '节假日' in holiday_data.index and '工作日' in holiday_data.index:
                holiday_count = holiday_data.loc['节假日', '客流数']
                weekday_count = holiday_data.loc['工作日', '客流数']
                holiday_satisfaction = holiday_data.loc['节假日', '平均满意度']
                weekday_satisfaction = holiday_data.loc['工作日', '平均满意度']
                
                if holiday_satisfaction < weekday_satisfaction - 0.2:
                    self.suggestions.append(
                        f"【节假日管理建议】节假日客流集中但满意度({holiday_satisfaction:.2f})低于"
                        f"工作日({weekday_satisfaction:.2f})。建议：①节假日增加服务人员；"
                        f"②提前预约限流；③增加临时设施和休息区域。"
                    )
        
        if '消费时长相关性' in self.analysis_results:
            correlation = self.analysis_results['消费时长相关性']
            if correlation > 0.5:
                self.suggestions.append(
                    f"【消费提升建议】游玩时长与消费金额呈较强正相关(r={correlation:.2f})。"
                    f"建议：①增加景区内餐饮和休息设施，延长游客停留时间；"
                    f"②设置沿途购物点和文创商店；③推出景区内消费套餐。"
                )
        
        if not self.suggestions:
            self.suggestions.append(
                "【综合建议】当前景区运营状况良好，建议继续保持现有服务水平，"
                "定期收集游客反馈，持续优化游客体验。"
            )
        
        print("✓ 已生成运营建议:")
        for i, suggestion in enumerate(self.suggestions, 1):
            print(f"\n  {i}. {suggestion}")
    
    def export_results(self):
        """导出分析结果"""
        print("\n" + "=" * 60)
        print("【步骤9】导出分析结果")
        print("=" * 60)
        
        self._export_summary()
        self._export_high_value_visitors()
        
        print(f"\n✓ 所有结果已导出至: {self.output_dir}/")
    
    def _export_summary(self):
        """导出分析总结TXT"""
        summary_lines = []
        summary_lines.append("=" * 70)
        summary_lines.append("           文旅景区客流分析报告")
        summary_lines.append("=" * 70)
        summary_lines.append(f"报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        summary_lines.append(f"数据文件: {self.data_path}")
        summary_lines.append("")
        
        summary_lines.append("-" * 70)
        summary_lines.append("一、数据概况")
        summary_lines.append("-" * 70)
        summary_lines.append(f"有效数据记录: {len(self.df_clean)} 条")
        if '入园日期' in self.df_clean.columns:
            date_range = f"{self.df_clean['入园日期'].min()} 至 {self.df_clean['入园日期'].max()}"
            summary_lines.append(f"数据日期范围: {date_range}")
        summary_lines.append("")
        
        summary_lines.append("-" * 70)
        summary_lines.append("二、客流趋势分析")
        summary_lines.append("-" * 70)
        if '日客流趋势' in self.analysis_results:
            daily = self.analysis_results['日客流趋势']
            summary_lines.append(f"日均客流: {daily['客流数'].mean():.0f} 人")
            summary_lines.append(f"最高日客流: {daily['客流数'].max()} 人")
            summary_lines.append(f"最低日客流: {daily['客流数'].min()} 人")
        if '节假日对比' in self.analysis_results:
            summary_lines.append("\n节假日vs工作日对比:")
            summary_lines.append(str(self.analysis_results['节假日对比']))
        summary_lines.append("")
        
        summary_lines.append("-" * 70)
        summary_lines.append("三、客流分布分析")
        summary_lines.append("-" * 70)
        if '时段分布' in self.analysis_results:
            summary_lines.append("\n入园时段分布:")
            for time, count in self.analysis_results['时段分布'].items():
                summary_lines.append(f"  {time}: {count} 人")
        if '景点热度' in self.analysis_results:
            summary_lines.append("\n景点热度排行:")
            for i, (spot, count) in enumerate(self.analysis_results['景点热度'].items(), 1):
                summary_lines.append(f"  {i}. {spot}: {count} 次")
        if '省份分布' in self.analysis_results:
            summary_lines.append("\n游客来源省份TOP10:")
            for i, (province, count) in enumerate(self.analysis_results['省份分布'].head(10).items(), 1):
                summary_lines.append(f"  {i}. {province}: {count} 人")
        summary_lines.append("")
        
        summary_lines.append("-" * 70)
        summary_lines.append("四、消费分析")
        summary_lines.append("-" * 70)
        if '消费金额' in self.df_clean.columns:
            summary_lines.append(f"总消费金额: {self.df_clean['消费金额'].sum():.0f} 元")
            summary_lines.append(f"人均消费: {self.df_clean['消费金额'].mean():.0f} 元")
            summary_lines.append(f"最高单笔消费: {self.df_clean['消费金额'].max():.0f} 元")
        if '消费时长相关性' in self.analysis_results:
            summary_lines.append(f"\n消费与游玩时长相关系数: {self.analysis_results['消费时长相关性']:.3f}")
        summary_lines.append("")
        
        summary_lines.append("-" * 70)
        summary_lines.append("五、体验分析")
        summary_lines.append("-" * 70)
        if '满意度评分' in self.df_clean.columns:
            summary_lines.append(f"平均满意度: {self.df_clean['满意度评分'].mean():.2f} 分")
            summary_lines.append(f"满意度中位数: {self.df_clean['满意度评分'].median():.2f} 分")
        if '高满意度游客特征' in self.analysis_results:
            high_sat = self.analysis_results['高满意度游客特征']
            summary_lines.append(f"\n高满意度游客(≥4.5分)特征:")
            summary_lines.append(f"  人数: {high_sat['人数']} 人")
            summary_lines.append(f"  平均游玩时长: {high_sat['平均游玩时长']:.0f} 分钟")
            summary_lines.append(f"  平均消费: {high_sat['平均消费']:.0f} 元")
            summary_lines.append(f"  平均打卡景点数: {high_sat['平均打卡景点数']:.1f} 个")
        summary_lines.append("")
        
        summary_lines.append("-" * 70)
        summary_lines.append("六、运营优化建议")
        summary_lines.append("-" * 70)
        for i, suggestion in enumerate(self.suggestions, 1):
            summary_lines.append(f"\n{i}. {suggestion}")
        summary_lines.append("")
        
        summary_lines.append("=" * 70)
        summary_lines.append("                    报告结束")
        summary_lines.append("=" * 70)
        
        summary_path = os.path.join(self.output_dir, '分析总结.txt')
        with open(summary_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(summary_lines))
        
        print(f"  ✓ 保存: {summary_path}")
    
    def _export_high_value_visitors(self):
        """导出高价值游客数据"""
        if self.df_clean is None or len(self.df_clean) == 0:
            return
        
        df_value = self.df_clean.copy()
        
        if '消费金额' in df_value.columns:
            consumption_threshold = df_value['消费金额'].quantile(0.75)
        else:
            consumption_threshold = 0
        
        if '满意度评分' in df_value.columns:
            satisfaction_threshold = 4.0
        else:
            satisfaction_threshold = 0
        
        if '打卡景点数' in df_value.columns:
            spots_threshold = df_value['打卡景点数'].quantile(0.5)
        else:
            spots_threshold = 0
        
        high_value_mask = (
            (df_value['消费金额'] >= consumption_threshold) &
            (df_value['满意度评分'] >= satisfaction_threshold) &
            (df_value['打卡景点数'] >= spots_threshold)
        )
        
        high_value_visitors = df_value[high_value_mask].copy()
        
        export_columns = [col for col in REQUIRED_COLUMNS if col in high_value_visitors.columns]
        export_columns.extend(['年龄分组', '是否节假日', '打卡景点数'])
        export_columns = list(dict.fromkeys(export_columns))
        
        high_value_export = high_value_visitors[export_columns]
        
        excel_path = os.path.join(self.output_dir, '高价值游客数据.xlsx')
        high_value_export.to_excel(excel_path, index=False, engine='openpyxl')
        
        print(f"  ✓ 保存: {excel_path}")
        print(f"    高价值游客数: {len(high_value_export)} 人")
    
    def run_analysis(self):
        """运行完整分析流程"""
        print("\n" + "=" * 60)
        print("       文旅景区客流分析脚本 - 开始运行")
        print("=" * 60)
        
        if not self.load_data():
            return False
        
        if not self.process_data():
            return False
        
        self.analyze_trends()
        self.analyze_distribution()
        self.analyze_consumption()
        self.analyze_experience()
        self.generate_visualizations()
        self.generate_suggestions()
        self.export_results()
        
        print("\n" + "=" * 60)
        print("       分析完成！")
        print("=" * 60)
        print(f"\n输出文件目录: {os.path.abspath(self.output_dir)}/")
        print("  - 01_客流趋势折线图.png")
        print("  - 02_景点热度柱状图.png")
        print("  - 03_游客来源省份饼图.png")
        print("  - 04_消费游玩时长散点图.png")
        print("  - 05_满意度分布直方图.png")
        print("  - 分析总结.txt")
        print("  - 高价值游客数据.xlsx")
        
        return True


def main():
    """主函数"""
    data_path = 'data/visitor_data.csv'
    output_dir = 'output'
    
    analyzer = ScenicSpotAnalyzer(data_path, output_dir)
    analyzer.run_analysis()


if __name__ == '__main__':
    main()
