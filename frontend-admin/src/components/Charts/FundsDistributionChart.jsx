import React from 'react';
import ReactECharts from 'echarts-for-react';
import * as echarts from 'echarts';
import { Card } from 'antd';

const FundsDistributionChart = ({ funds }) => {
  // Process data for the chart - group funds by type
  const processData = () => {
    const typeMap = {};

    funds.forEach(fund => {
      if (!typeMap[fund.type]) {
        typeMap[fund.type] = 0;
      }
      typeMap[fund.type]++;
    });

    const types = Object.keys(typeMap);
    const counts = types.map(type => typeMap[type]);

    const pieData = types.map((type, index) => ({
      name: type,
      value: counts[index]
    }));

    return { pieData, types };
  };

  const { pieData } = processData();

  const option = {

    tooltip: {
      trigger: 'item',
      formatter: '{a} <br/>{b}: {c} ({d}%)',
    },
    legend: {
      orient: 'vertical',
      left: 'left',
    },
    series: [
      {
        name: '基金类型',
        type: 'pie',
        radius: '50%',
        data: pieData,
        emphasis: {
          itemStyle: {
            shadowBlur: 10,
            shadowOffsetX: 0,
            shadowColor: 'rgba(0, 0, 0, 0.5)',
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

export default FundsDistributionChart;