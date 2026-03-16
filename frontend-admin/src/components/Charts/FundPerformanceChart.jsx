import React from 'react';
import ReactECharts from 'echarts-for-react';
import * as echarts from 'echarts';

const FundPerformanceChart = ({ funds }) => {
  // For demo purposes, we'll create a simple performance chart
  // In a real app, this would use actual performance data
  
  // Get top 5 funds by daily growth rate
  const sortedFunds = [...funds].sort((a, b) => 
    (b.dailyGrowthRate || 0) - (a.dailyGrowthRate || 0)
  ).slice(0, 5);
  
  const fundNames = sortedFunds.map(fund => fund.name);
  const growthRates = sortedFunds.map(fund => (fund.dailyGrowthRate || 0) * 100); // Convert to percentage

  const option = {
    title: {
      text: '基金表现',
      left: 'center',
    },
    tooltip: {
      trigger: 'axis',
      axisPointer: {
        type: 'shadow',
      },
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      top: '10%',
      containLabel: true,
    },
    xAxis: {
      type: 'value',
      name: '增长率 (%)',
      axisLabel: {
        formatter: '{value}%',
      },
    },
    yAxis: {
      type: 'category',
      data: fundNames,
      axisLabel: {
        interval: 0,
        rotate: 0,
      },
    },
    series: [
      {
        name: '增长率',
        type: 'bar',
        data: growthRates,
        label: {
          show: true,
          position: 'right',
          formatter: '{c}%',
        },
        itemStyle: {
          color: (params) => {
            return params.value >= 0 ? '#5470c6' : '#ee6666';
          },
        },
      },
    ],
  };

  return (
    <div style={{ height: '400px' }}>
      <ReactECharts 
        option={option} 
        style={{ height: '100%', width: '100%' }} 
        opts={{ renderer: 'canvas' }}
      />
    </div>
  );
};

export default FundPerformanceChart;