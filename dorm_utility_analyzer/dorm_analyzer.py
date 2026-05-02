import csv
from collections import defaultdict
from datetime import datetime
import statistics


def read_data(file_path):
    """从CSV文件读取数据"""
    data = []
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                row['用水量(吨)'] = float(row['用水量(吨)'])
                row['用电量(度)'] = float(row['用电量(度)'])
                row['水费(元)'] = float(row['水费(元)'])
                row['电费(元)'] = float(row['电费(元)'])
                row['总费用(元)'] = row['水费(元)'] + row['电费(元)']
                data.append(row)
    except FileNotFoundError:
        print(f"错误：文件 {file_path} 未找到")
        return None
    except KeyError as e:
        print(f"错误：CSV文件缺少必要字段 {e}")
        return None
    except ValueError as e:
        print(f"错误：数据格式不正确 {e}")
        return None
    return data


def analyze_by_dorm(data):
    """按宿舍统计总费用"""
    dorm_stats = defaultdict(lambda: {
        '总用水量(吨)': 0,
        '总用电量(度)': 0,
        '总水费(元)': 0,
        '总电费(元)': 0,
        '总费用(元)': 0,
        '月份数': 0
    })
    
    for row in data:
        dorm = row['宿舍号']
        dorm_stats[dorm]['总用水量(吨)'] += row['用水量(吨)']
        dorm_stats[dorm]['总用电量(度)'] += row['用电量(度)']
        dorm_stats[dorm]['总水费(元)'] += row['水费(元)']
        dorm_stats[dorm]['总电费(元)'] += row['电费(元)']
        dorm_stats[dorm]['总费用(元)'] += row['总费用(元)']
        dorm_stats[dorm]['月份数'] += 1
    
    result = []
    for dorm, stats in dorm_stats.items():
        result.append({
            '宿舍号': dorm,
            '总用水量(吨)': stats['总用水量(吨)'],
            '总用电量(度)': stats['总用电量(度)'],
            '总水费(元)': stats['总水费(元)'],
            '总电费(元)': stats['总电费(元)'],
            '总费用(元)': stats['总费用(元)'],
            '月均费用(元)': round(stats['总费用(元)'] / stats['月份数'], 2)
        })
    
    return sorted(result, key=lambda x: x['总费用(元)'], reverse=True)


def analyze_by_month(data):
    """按月份统计总费用"""
    month_stats = defaultdict(lambda: {
        '总用水量(吨)': 0,
        '总用电量(度)': 0,
        '总水费(元)': 0,
        '总电费(元)': 0,
        '总费用(元)': 0,
        '宿舍数': 0
    })
    
    for row in data:
        month = row['月份']
        month_stats[month]['总用水量(吨)'] += row['用水量(吨)']
        month_stats[month]['总用电量(度)'] += row['用电量(度)']
        month_stats[month]['总水费(元)'] += row['水费(元)']
        month_stats[month]['总电费(元)'] += row['电费(元)']
        month_stats[month]['总费用(元)'] += row['总费用(元)']
        month_stats[month]['宿舍数'] += 1
    
    result = []
    for month, stats in month_stats.items():
        result.append({
            '月份': month,
            '总用水量(吨)': stats['总用水量(吨)'],
            '总用电量(度)': stats['总用电量(度)'],
            '总水费(元)': stats['总水费(元)'],
            '总电费(元)': stats['总电费(元)'],
            '总费用(元)': stats['总费用(元)'],
            '宿舍均费用(元)': round(stats['总费用(元)'] / stats['宿舍数'], 2)
        })
    
    return sorted(result, key=lambda x: x['月份'])


def detect_anomalies(data, iqr_factor=1.5):
    """检测费用异常偏高的宿舍
    
    异常检测逻辑（使用四分位距IQR方法，对异常值更稳健）：
    1. 计算每个宿舍的月均费用
    2. 计算所有宿舍月均费用的中位数和四分位距(IQR)
    3. 月均费用超过 (Q3 + IQR * iqr_factor) 的视为异常
    注：IQR = Q3 - Q1，默认使用1.5倍IQR作为异常阈值
    """
    # 先按宿舍统计
    dorm_analysis = analyze_by_dorm(data)
    
    # 获取所有宿舍的月均费用并排序
    monthly_avg_costs = sorted([d['月均费用(元)'] for d in dorm_analysis])
    
    if len(monthly_avg_costs) < 4:
        return []
    
    # 计算四分位数
    n = len(monthly_avg_costs)
    q1_index = n // 4
    q3_index = (3 * n) // 4
    
    q1 = monthly_avg_costs[q1_index]
    q3 = monthly_avg_costs[q3_index]
    iqr = q3 - q1
    
    # 计算中位数（用于展示）
    median = statistics.median(monthly_avg_costs)
    
    # 异常阈值（上界）
    anomaly_threshold = q3 + iqr * iqr_factor
    
    # 找出异常宿舍
    anomalies = []
    for dorm in dorm_analysis:
        if dorm['月均费用(元)'] > anomaly_threshold:
            anomalies.append({
                '宿舍号': dorm['宿舍号'],
                '月均费用(元)': dorm['月均费用(元)'],
                '中位数费用(元)': round(median, 2),
                '超出金额(元)': round(dorm['月均费用(元)'] - median, 2),
                '超出比例(%)': round((dorm['月均费用(元)'] - median) / median * 100, 2)
            })
    
    return anomalies


def output_results(data, dorm_analysis, month_analysis, anomalies, output_file):
    """输出结果到控制台和CSV文件"""
    
    # 输出到控制台
    print("=" * 80)
    print("宿舍水电费统计分析报告")
    print(f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)
    
    print("\n【一、按宿舍统计总费用】")
    print("-" * 80)
    print(f"{'宿舍号':<10} {'总用水量(吨)':<15} {'总用电量(度)':<15} {'总费用(元)':<15} {'月均费用(元)':<15}")
    print("-" * 80)
    for dorm in dorm_analysis:
        print(f"{dorm['宿舍号']:<12} {dorm['总用水量(吨)']:<17.0f} {dorm['总用电量(度)']:<17.0f} {dorm['总费用(元)']:<17.2f} {dorm['月均费用(元)']:<17.2f}")
    
    print("\n【二、按月份统计总费用】")
    print("-" * 80)
    print(f"{'月份':<12} {'总用水量(吨)':<15} {'总用电量(度)':<15} {'总费用(元)':<15} {'宿舍均费用(元)':<15}")
    print("-" * 80)
    for month in month_analysis:
        print(f"{month['月份']:<14} {month['总用水量(吨)']:<17.0f} {month['总用电量(度)']:<17.0f} {month['总费用(元)']:<17.2f} {month['宿舍均费用(元)']:<17.2f}")
    
    print("\n【三、费用异常偏高宿舍检测】")
    print("-" * 80)
    if anomalies:
        print(f"{'宿舍号':<10} {'月均费用(元)':<15} {'中位数费用(元)':<15} {'超出金额(元)':<15} {'超出比例(%)':<15}")
        print("-" * 80)
        for anomaly in anomalies:
            print(f"{anomaly['宿舍号']:<12} {anomaly['月均费用(元)']:<17.2f} {anomaly['中位数费用(元)']:<17.2f} {anomaly['超出金额(元)']:<17.2f} {anomaly['超出比例(%)']:<17.2f}")
    else:
        print("未检测到费用异常偏高的宿舍")
    
    print("\n" + "=" * 80)
    print(f"分析报告已保存至：{output_file}")
    print("=" * 80)
    
    # 输出到CSV文件
    with open(output_file, 'w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        
        # 写入标题
        writer.writerow(["宿舍水电费统计分析报告"])
        writer.writerow([f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"])
        writer.writerow([])
        
        # 按宿舍统计
        writer.writerow(["【一、按宿舍统计总费用】"])
        writer.writerow(['宿舍号', '总用水量(吨)', '总用电量(度)', '总水费(元)', '总电费(元)', '总费用(元)', '月均费用(元)'])
        for dorm in dorm_analysis:
            writer.writerow([
                dorm['宿舍号'],
                dorm['总用水量(吨)'],
                dorm['总用电量(度)'],
                dorm['总水费(元)'],
                dorm['总电费(元)'],
                dorm['总费用(元)'],
                dorm['月均费用(元)']
            ])
        writer.writerow([])
        
        # 按月份统计
        writer.writerow(["【二、按月份统计总费用】"])
        writer.writerow(['月份', '总用水量(吨)', '总用电量(度)', '总水费(元)', '总电费(元)', '总费用(元)', '宿舍均费用(元)'])
        for month in month_analysis:
            writer.writerow([
                month['月份'],
                month['总用水量(吨)'],
                month['总用电量(度)'],
                month['总水费(元)'],
                month['总电费(元)'],
                month['总费用(元)'],
                month['宿舍均费用(元)']
            ])
        writer.writerow([])
        
        # 异常检测
        writer.writerow(["【三、费用异常偏高宿舍检测】"])
        if anomalies:
            writer.writerow(['宿舍号', '月均费用(元)', '中位数费用(元)', '超出金额(元)', '超出比例(%)'])
            for anomaly in anomalies:
                writer.writerow([
                    anomaly['宿舍号'],
                    anomaly['月均费用(元)'],
                    anomaly['中位数费用(元)'],
                    anomaly['超出金额(元)'],
                    anomaly['超出比例(%)']
                ])
        else:
            writer.writerow(["未检测到费用异常偏高的宿舍"])


def main():
    """主函数"""
    input_file = 'data.csv'
    output_file = 'analysis_result.csv'
    
    print("正在读取数据...")
    data = read_data(input_file)
    if not data:
        return
    
    print(f"成功读取 {len(data)} 条记录\n")
    
    # 执行分析
    print("正在按宿舍统计...")
    dorm_analysis = analyze_by_dorm(data)
    
    print("正在按月份统计...")
    month_analysis = analyze_by_month(data)
    
    print("正在检测异常...")
    anomalies = detect_anomalies(data)
    
    print("\n分析完成，正在生成报告...\n")
    
    # 输出结果
    output_results(data, dorm_analysis, month_analysis, anomalies, output_file)


if __name__ == "__main__":
    main()