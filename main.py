#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
文旅景区客流分析脚本
功能：对景区客流数据进行多维度分析，输出可视化图表和运营建议
作者：TraeAI
版本：1.0
日期：2026-03-25
"""

import os
import sys
import warnings
warnings.filterwarnings('ignore')

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib as mpl
from matplotlib import rcParams
from matplotlib.font_manager import FontProperties
import numpy as np
from datetime import datetime, date
import calendar
import re

# 配置matplotlib中文显示
rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'DejaVu Sans']
rcParams['axes.unicode_minus'] = False
rcParams['figure.dpi'] = 150
rcParams['figure.figsize'] = (10, 6)
rcParams['font.size'] = 10
rcParams['axes.titlesize'] = 12
rcParams['axes.labelsize'] = 10
rcParams['xtick.labelsize'] = 9
rcParams['ytick.labelsize'] = 9

# 定义节假日列表（可根据实际情况修改）
HOLIDAYS = [
    '2026-01-01', '2026-01-28', '2026-01-29', '2026-01-30', '2026-01-31', '2026-02-01', '2026-02-02',
    '2026-04-04', '2026-04-05', '2026-04-06',
    '2026-05-01', '2026-05-02', '2026-05-03',
    '2026-06-22', '2026-06-23', '2026-06-24',
    '2026-10-01', '2026-10-02', '2026-10-03', '2026-10-04', '2026-10-05', '2026-10-06', '2026-10-07',
]

# 年龄分组配置
AGE_GROUPS = {
    '0-18岁': (0, 18),
    '19-30岁': (19, 30),
    '31-45岁': (31, 45),
    '46-60岁': (46, 60),
    '60岁以上': (61, 150)
}

# 配色方案（景区主题配色）
COLORS = {
    'primary': '#2E7D32',
    'secondary': '#388E3C',
    'accent': '#43A047',
    'warning': '#FF9800',
    'danger': '#F44336',
    'info': '#2196F3',
    'palette': ['#E53935', '#FF9800', '#FFEB3B', '#4CAF50', '#2196F3', '#9C27B0', '#00BCD4', '#FF5722', '#8BC34A', '#03A9F4']
}

class TouristDataAnalyzer:
    def __init__(self, data_path, output_dir='output'):
        self.data_path = data_path
        self.output_dir = output_dir
        self.df = None
        self.raw_df = None
        self.charts_dir = os.path.join(output_dir, 'charts')
        self.recommendations = []
        
        os.makedirs(output_dir, exist_ok=True)
        os.makedirs(self.charts_dir, exist_ok=True)
        
    def load_data(self):
        try:
            if self.data_path.endswith('.csv'):
                self.raw_df = pd.read_csv(self.data_path, encoding='utf-8-sig')
            elif self.data_path.endswith(('.xlsx', '.xls')):
                self.raw_df = pd.read_excel(self.data_path)
            else:
                raise ValueError("不支持的文件格式，请使用CSV或Excel文件")
            
            required_columns = ['游客ID', '入园日期', '入园时段', '性别', '年龄', '来源省份', '游玩时长', '消费金额', '景点打卡', '满意度评分']
            missing_cols = [col for col in required_columns if col not in self.raw_df.columns]
            if missing_cols:
                raise ValueError(f"缺失必要字段：{', '.join(missing_cols)}")
            
            print(f"数据加载成功，共 {self.raw_df.shape[0]} 条记录")
            return True
        except Exception as e:
            print(f"数据加载失败：{str(e)}")
            return False
    
    def preprocess_data(self):
        if self.raw_df is None:
            return False
        
        self.df = self.raw_df.copy()
        
        # 入园日期处理
        try:
            self.df['入园日期'] = pd.to_datetime(self.df['入园日期'], errors='coerce')
            self.df = self.df.dropna(subset=['入园日期'])
            self.df['周几'] = self.df['入园日期'].dt.day_name()
            weekday_map = {'Monday': '周一', 'Tuesday': '周二', 'Wednesday': '周三', 'Thursday': '周四', 
                         'Friday': '周五', 'Saturday': '周六', 'Sunday': '周日'}
            self.df['周几'] = self.df['周几'].map(weekday_map)
            self.df['月份'] = self.df['入园日期'].dt.month
            self.df['年份'] = self.df['入园日期'].dt.year
            self.df['是否节假日'] = self.df['入园日期'].dt.strftime('%Y-%m-%d').isin(HOLIDAYS) | (self.df['周几'].isin(['周六', '周日']))
        except Exception as e:
            print(f"日期处理出错：{str(e)}")
        
        # 年龄分组
        try:
            self.df['年龄'] = pd.to_numeric(self.df['年龄'], errors='coerce').fillna(30)
            def get_age_group(age):
                for group, (min_age, max_age) in AGE_GROUPS.items():
                    if min_age <= age <= max_age:
                        return group
                return '未知'
            self.df['年龄分组'] = self.df['年龄'].apply(get_age_group)
        except Exception as e:
            print(f"年龄处理出错：{str(e)}")
            self.df['年龄分组'] = '未知'
        
        # 消费金额处理
        try:
            self.df['消费金额'] = pd.to_numeric(self.df['消费金额'], errors='coerce').fillna(0)
            self.df.loc[self.df['消费金额'] < 0, '消费金额'] = 0
        except Exception as e:
            print(f"消费金额处理出错：{str(e)}")
        
        # 游玩时长处理
        try:
            self.df['游玩时长'] = pd.to_numeric(self.df['游玩时长'], errors='coerce').fillna(0)
            # 过滤游玩时长<10分钟的无效数据
            initial_count = len(self.df)
            self.df = self.df[self.df['游玩时长'] >= 10]
            print(f"过滤无效数据：移除 {initial_count - len(self.df)} 条记录")
        except Exception as e:
            print(f"游玩时长处理出错：{str(e)}")
        
        # 满意度评分处理
        try:
            self.df['满意度评分'] = pd.to_numeric(self.df['满意度评分'], errors='coerce').fillna(3)
        except Exception as e:
            print(f"满意度评分处理出错：{str(e)}")
        
        print(f"数据预处理完成，有效数据 {len(self.df)} 条")
        return True
    
    def analyze_visitor_trend(self):
        trend_data = {}
        
        # 日客流
        daily_visitors = self.df.groupby(self.df['入园日期'].dt.date).size().reset_index(name='客流数')
        daily_visitors['入园日期'] = pd.to_datetime(daily_visitors['入园日期'])
        trend_data['日客流'] = daily_visitors
        
        # 周客流
        weekly_visitors = self.df.groupby([self.df['年份'], self.df['入园日期'].dt.isocalendar().week]).size().reset_index(name='客流数')
        trend_data['周客流'] = weekly_visitors
        
        # 月客流
        monthly_visitors = self.df.groupby([self.df['年份'], self.df['月份']]).size().reset_index(name='客流数')
        trend_data['月客流'] = monthly_visitors
        
        # 节假日vs工作日
        holiday_vs_workday = self.df.groupby('是否节假日').size().reset_index(name='客流数')
        holiday_vs_workday['类型'] = holiday_vs_workday['是否节假日'].map({True: '节假日/周末', False: '工作日'})
        trend_data['节假日工作日对比'] = holiday_vs_workday
        
        return trend_data
    
    def analyze_visitor_distribution(self):
        dist_data = {}
        
        # 入园时段分析
        time_order = ['00:00-02:00', '02:00-04:00', '04:00-06:00', '06:00-08:00',
                    '08:00-10:00', '10:00-12:00', '12:00-14:00', '14:00-16:00',
                    '16:00-18:00', '18:00-20:00', '20:00-22:00', '22:00-24:00']
        self.df['入园时段'] = pd.Categorical(self.df['入园时段'], categories=time_order, ordered=True)
        time_dist = self.df.groupby('入园时段').size().reset_index(name='人数')
        dist_data['时段分布'] = time_dist
        
        # 景点热度分析
        all_attractions = []
        for attractions in self.df['景点打卡'].dropna():
            all_attractions.extend([a.strip() for a in str(attractions).split(',')])
        attraction_counts = pd.Series(all_attractions).value_counts().reset_index(name='打卡次数')
        attraction_counts.columns = ['景点名称', '打卡次数']
        dist_data['景点热度'] = attraction_counts
        
        # 省份来源TOP10
        province_dist = self.df.groupby('来源省份').size().reset_index(name='人数').sort_values('人数', ascending=False)
        dist_data['省份来源'] = province_dist
        
        return dist_data
    
    def analyze_consumption(self):
        consumption_data = {}
        
        # 各年龄段人均消费
        age_consumption = self.df.groupby('年龄分组')['消费金额'].agg(['mean', 'count']).reset_index()
        age_consumption.columns = ['年龄分组', '人均消费', '人数']
        consumption_data['年龄段消费'] = age_consumption
        
        # 各省份人均消费
        province_consumption = self.df.groupby('来源省份')['消费金额'].agg(['mean', 'count']).reset_index()
        province_consumption.columns = ['省份', '人均消费', '人数']
        province_consumption = province_consumption.sort_values('人均消费', ascending=False)
        consumption_data['省份消费'] = province_consumption
        
        # 消费与游玩时长相关性
        corr = self.df[['消费金额', '游玩时长']].corr().iloc[0, 1]
        consumption_data['消费时长相关性'] = corr
        
        return consumption_data
    
    def analyze_experience(self):
        experience_data = {}
        
        # 满意度分布
        satisfaction_dist = self.df['满意度评分'].value_counts().sort_index()
        experience_data['满意度分布'] = satisfaction_dist
        
        # 高满意度游客（评分>=4）
        high_satisfaction = self.df[self.df['满意度评分'] >= 4]
        experience_data['高满意度游客'] = high_satisfaction
        
        # 高满意度游客特征
        high_satisfaction_features = {
            '平均游玩时长': high_satisfaction['游玩时长'].mean(),
            '平均消费金额': high_satisfaction['消费金额'].mean(),
            '最常打卡景点': high_satisfaction['景点打卡'].str.split(',').explode().str.strip().value_counts().head(3)
        }
        experience_data['高满意度特征'] = high_satisfaction_features
        
        return experience_data
    
    def generate_charts(self, trend_data, dist_data, consumption_data, experience_data):
        # 1. 客流趋势折线图
        self._plot_visitor_trend(trend_data['日客流'])
        
        # 2. 景点热度柱状图
        self._plot_attraction_heat(dist_data['景点热度'])
        
        # 3. 游客来源省份饼图
        self._plot_province_pie(dist_data['省份来源'])
        
        # 4. 消费-游玩时长散点图
        self._plot_consumption_scatter()
        
        # 5. 满意度评分分布直方图
        self._plot_satisfaction_hist(experience_data['满意度分布'])
    
    def _plot_visitor_trend(self, daily_data):
        fig, ax = plt.subplots(figsize=(12, 6))
        daily_data['入园日期'] = pd.to_datetime(daily_data['入园日期'])
        daily_data.plot(x='入园日期', y='客流数', ax=ax, color=COLORS['primary'], linewidth=2, marker='o', markersize=4)
        
        holiday_dates = daily_data[daily_data['入园日期'].dt.strftime('%Y-%m-%d').isin(HOLIDAYS)]
        if len(holiday_dates) > 0:
            ax.scatter(holiday_dates['入园日期'].values, holiday_dates['客流数'].values, color=COLORS['warning'], s=100, zorder=5, label='节假日')
        
        ax.set_title('景区日客流趋势图', fontweight='bold', pad=20)
        ax.set_xlabel('日期')
        ax.set_ylabel('客流数')
        ax.legend()
        ax.grid(True, alpha=0.3)
        plt.xticks(rotation=45)
        plt.tight_layout()
        plt.savefig(os.path.join(self.charts_dir, '客流趋势图.png'), dpi=300, bbox_inches='tight')
        plt.close()
    
    def _plot_attraction_heat(self, attraction_data):
        top8 = attraction_data.head(8)
        fig, ax = plt.subplots(figsize=(14, 8))
        bars = ax.bar(top8['景点名称'], top8['打卡次数'], color=COLORS['palette'][:8])
        
        ax.set_title('景点热度排行TOP8', fontweight='bold', pad=25, fontsize=14)
        ax.set_xlabel('景点名称', fontsize=12, labelpad=15)
        ax.set_ylabel('打卡次数', fontsize=12, labelpad=15)
        ax.tick_params(axis='both', which='major', labelsize=10)
        plt.xticks(rotation=45, ha='right')
        
        for bar in bars:
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height + max(top8['打卡次数'])*0.015,
                    f'{int(height)}',
                    ha='center', va='bottom', fontsize=10)
        
        plt.tight_layout(pad=3.0)
        plt.savefig(os.path.join(self.charts_dir, '景点热度排行.png'), dpi=300, bbox_inches='tight')
        plt.close()
    
    def _plot_province_pie(self, province_data):
        top10 = province_data.head(10)
        others = pd.DataFrame([['其他', province_data[10:]['人数'].sum()]], columns=['来源省份', '人数'])
        pie_data = pd.concat([top10, others], ignore_index=True)
        
        fig, ax = plt.subplots(figsize=(14, 10))
        wedges, texts, autotexts = ax.pie(pie_data['人数'], 
                                          labels=pie_data['来源省份'], 
                                          autopct='%1.1f%%',
                                          colors=COLORS['palette'][:11], 
                                          startangle=90,
                                          labeldistance=1.1,
                                          pctdistance=0.85,
                                          wedgeprops=dict(width=0.3, edgecolor='w'))
        
        plt.setp(texts, size=10)
        plt.setp(autotexts, size=9, weight='bold')
        ax.set_title('游客来源省份分布TOP10', fontweight='bold', pad=30, fontsize=14)
        
        plt.tight_layout(pad=3.0)
        plt.savefig(os.path.join(self.charts_dir, '游客来源省份分布.png'), dpi=300, bbox_inches='tight')
        plt.close()
    
    def _plot_consumption_scatter(self):
        fig, ax = plt.subplots(figsize=(10, 6))
        age_groups = self.df['年龄分组'].unique()
        colors = COLORS['palette'][:len(age_groups)]
        
        for i, group in enumerate(age_groups):
            group_data = self.df[self.df['年龄分组'] == group]
            ax.scatter(group_data['游玩时长'], group_data['消费金额'], label=group, color=colors[i], alpha=0.6, s=30)
        
        ax.set_title('消费金额与游玩时长相关性分析', fontweight='bold', pad=20)
        ax.set_xlabel('游玩时长（分钟）')
        ax.set_ylabel('消费金额（元）')
        ax.legend()
        ax.grid(True, alpha=0.3)
        plt.tight_layout()
        plt.savefig(os.path.join(self.charts_dir, '消费游玩时长散点图.png'), dpi=300, bbox_inches='tight')
        plt.close()
    
    def _plot_satisfaction_hist(self, satisfaction_data):
        fig, ax = plt.subplots(figsize=(12, 8))
        bars = ax.bar(satisfaction_data.index.astype(str), satisfaction_data.values, color=COLORS['primary'], width=0.6)
        
        ax.set_title('游客满意度评分分布', fontweight='bold', pad=25, fontsize=14)
        ax.set_xlabel('满意度评分', fontsize=12, labelpad=15)
        ax.set_ylabel('人数', fontsize=12, labelpad=15)
        ax.tick_params(axis='both', which='major', labelsize=10)
        ax.grid(True, alpha=0.3, axis='y')
        
        # 在柱子上方显示数值
        for bar in bars:
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height + max(satisfaction_data.values)*0.02,
                    f'{int(height)}',
                    ha='center', va='bottom', fontsize=10)
        
        plt.tight_layout(pad=3.0)
        plt.savefig(os.path.join(self.charts_dir, '游客满意度分布.png'), dpi=300, bbox_inches='tight')
        plt.close()
    
    def generate_recommendations(self, trend_data, dist_data, consumption_data, experience_data):
        recommendations = []
        recommendations.append('=' * 60)
        recommendations.append('文旅景区客流分析运营建议报告')
        recommendations.append('生成时间：' + datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
        recommendations.append('=' * 60)
        recommendations.append('')
        
        # 1. 客流趋势建议
        peak_hours = dist_data['时段分布'].sort_values('人数', ascending=False).head(3)['入园时段'].tolist()
        recommendations.append('【客流时段优化建议：')
        recommendations.append(f'- 客流高峰时段为：{", ".join(peak_hours)}')
        recommendations.append(f'- 建议在高峰时段增设引导人员，优化入园流程')
        recommendations.append('')
        
        # 2. 景点热度建议
        top_attractions = dist_data['景点热度'].head(3)['景点名称'].tolist()
        recommendations.append('【景点运营建议：')
        for attraction in top_attractions:
            peak_time = self._get_attraction_peak_time(attraction)
            recommendations.append(f'- {attraction} 景点高峰时段：{peak_time}')
        recommendations.append(f'- 建议热门景点实施分时游览，缓解人流')
        recommendations.append('')
        
        # 3. 消费建议
        top_consumption_provinces = consumption_data['省份消费'].head(3)['省份'].tolist()
        recommendations.append('【消费提升建议：')
        recommendations.append(f'- 消费能力较高的省份：{", ".join(top_consumption_provinces)}')
        recommendations.append('- 建议针对这些省份游客推广高端文创产品')
        recommendations.append(f'- 消费与游玩时长相关系数：{consumption_data["消费时长相关性"]:.2f}')
        recommendations.append('- 建议通过延长游客停留时间可提升消费')
        recommendations.append('')
        
        # 4. 游客来源建议
        top_provinces = dist_data['省份来源'].head(3)['来源省份'].tolist()
        recommendations.append('【客源市场建议：')
        recommendations.append(f'- 主要客源地：{", ".join(top_provinces)}')
        recommendations.append('- 建议加大这些地区增加宣传投入')
        recommendations.append('')
        
        # 5. 满意度建议
        high_sat_features = experience_data['高满意度特征']
        recommendations.append('【游客体验提升建议：')
        recommendations.append(f'- 高满意度游客平均游玩时长：{high_sat_features["平均游玩时长"]:.1f}分钟')
        recommendations.append(f'- 高满意度游客平均消费：{high_sat_features["平均消费金额"]:.1f}元')
        recommendations.append('- 建议优化热门景点同时关注配套设施')
        recommendations.append('')
        
        return '\n'.join(recommendations)
    
    def _get_attraction_peak_time(self, attraction_name):
        mask = self.df['景点打卡'].str.contains(attraction_name, na=False)
        attraction_visitors = self.df[mask]
        peak_time = attraction_visitors.groupby('入园时段').size().sort_values(ascending=False).head(1).index.tolist()
        return peak_time[0] if peak_time else '未知'
    
    def export_high_value_visitors(self):
        high_value = self.df[
            (self.df['消费金额'] > self.df['消费金额'].quantile(0.7)) &
            (self.df['满意度评分'] >= 4) &
            (self.df['游玩时长'] > self.df['游玩时长'].quantile(0.6))
        ]
        output_path = os.path.join(self.output_dir, '高价值游客数据.xlsx')
        high_value.to_excel(output_path, index=False)
        print(f"高价值游客数据已导出：{output_path}")
        return high_value
    
    def save_report(self, content, filename='分析总结.txt'):
        with open(os.path.join(self.output_dir, filename), 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"分析报告已保存：{filename}")
    
    def run(self):
        print("=" * 60)
        print("开始执行文旅景区客流分析...")
        print("=" * 60)
        
        if not self.load_data():
            return
        
        if not self.preprocess_data():
            return
        
        print("\n[1/5] 进行客流趋势分析...")
        trend_data = self.analyze_visitor_trend()
        
        print("[2/5] 进行客流分布分析...")
        dist_data = self.analyze_visitor_distribution()
        
        print("[3/5] 进行消费分析...")
        consumption_data = self.analyze_consumption()
        
        print("[4/5] 进行体验分析...")
        experience_data = self.analyze_experience()
        
        print("[5/5] 生成可视化图表...")
        self.generate_charts(trend_data, dist_data, consumption_data, experience_data)
        
        print("\n生成运营建议报告...")
        recommendations = self.generate_recommendations(trend_data, dist_data, consumption_data, experience_data)
        
        print("导出高价值游客数据...")
        self.export_high_value_visitors()
        
        summary = self._generate_summary(trend_data, dist_data, consumption_data, experience_data, recommendations)
        self.save_report(summary)
        
        print("\n" + "=" * 60)
        print("分析完成！输出文件位于：", self.output_dir)
        print("=" * 60)
    
    def _generate_summary(self, trend_data, dist_data, consumption_data, experience_data, recommendations):
        summary = []
        summary.append('=' * 60)
        summary.append('文旅景区客流分析总结报告')
        summary.append('=' * 60)
        summary.append('')
        summary.append('一、基本概况')
        summary.append('=' * 30)
        summary.append(f"数据时间范围：{self.df['入园日期'].min().strftime('%Y-%m-%d')} 至 {self.df['入园日期'].max().strftime('%Y-%m-%d')}")
        summary.append(f"有效游客记录：{len(self.df)} 人次")
        summary.append(f"总消费总额：{self.df['消费金额'].sum():.2f} 元")
        summary.append(f"平均游玩时长：{self.df['游玩时长'].mean():.1f} 分钟")
        summary.append('')
        
        summary.append('二、客流趋势分析')
        summary.append('=' * 30)
        holiday_ratio = trend_data['节假日工作日对比']
        if len(holiday_ratio) > 1:
            holiday_num = holiday_ratio[holiday_ratio['类型'] == '节假日/周末']['客流数'].values[0]
            workday_num = holiday_ratio[holiday_ratio['类型'] == '工作日']['客流数'].values[0]
            summary.append(f"节假日/周末客流：{holiday_num} 人次")
            summary.append(f"工作日客流：{workday_num} 人次")
        summary.append('')
        
        summary.append('三、客流分布分析')
        summary.append('=' * 30)
        summary.append(f"热门时段TOP3：{', '.join(dist_data['时段分布'].sort_values('人数', ascending=False).head(3)['入园时段'].tolist())}")
        summary.append(f"热门景点TOP3：{', '.join(dist_data['景点热度'].head(3)['景点名称'].tolist())}")
        summary.append(f"主要客源地TOP3：{', '.join(dist_data['省份来源'].head(3)['来源省份'].tolist())}")
        summary.append('')
        
        summary.append('四、消费分析')
        summary.append('=' * 30)
        summary.append(f"人均消费：{self.df['消费金额'].mean():.2f} 元")
        summary.append(f"消费能力最高年龄段：{consumption_data['年龄段消费'].sort_values('人均消费', ascending=False).iloc[0]['年龄分组']}")
        summary.append(f"消费与游玩时长相关系数：{consumption_data['消费时长相关性']:.2f}")
        summary.append('')
        
        summary.append('五、游客体验分析')
        summary.append('=' * 30)
        avg_satisfaction = self.df['满意度评分'].mean()
        summary.append(f"平均满意度评分：{avg_satisfaction:.2f} 分")
        summary.append(f"高满意度游客占比：{(len(experience_data['高满意度游客']) / len(self.df) * 100):.1f}%")
        summary.append('')
        
        summary.append('六、运营建议')
        summary.append('=' * 30)
        summary.append(recommendations)
        
        return '\n'.join(summary)

if __name__ == "__main__":
    DATA_PATH = "景区客流数据.csv"  # 只需修改此处数据文件路径
    analyzer = TouristDataAnalyzer(DATA_PATH)
    analyzer.run()
