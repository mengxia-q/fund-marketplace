import React from 'react';
import ReactECharts from 'echarts-for-react';
import * as echarts from 'echarts';
import { Card } from 'antd';

import { useTranslation } from 'react-i18next';

const OrdersTrendChart = ({ orders }) => {
  const { t } = useTranslation();
  // Process data for the chart - group orders by date
  const processData = () => {
    const dateMap = {};

    orders.forEach(order => {
      const date = new Date(order.createTime).toDateString();
      if (!dateMap[date]) {
        dateMap[date] = 0;
      }
      dateMap[date] += order.amount || 0;
    });

    const dates = Object.keys(dateMap).sort();
    const amounts = dates.map(date => dateMap[date]);

    return { dates, amounts };
  };

  const { dates, amounts } = processData();

  const option = {

    tooltip: {
      trigger: 'axis',
    },
    legend: {
      data: [t('dashboard.orderAmountSeries')],
      top: 0,
    },
    grid: {
      top: '15%',
      left: '3%',
      right: '4%',
      bottom: '10%',
      containLabel: true,
    },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: dates,
      axisLabel: {
        margin: 15, // Pull dates up slightly
      },
    },
    yAxis: {
      type: 'value',
      name: t('dashboard.amountAxis'),
    },
    series: [
      {
        name: t('dashboard.orderAmountSeries'),
        type: 'line',
        stack: 'Total',
        data: amounts,
        smooth: true,
        lineStyle: {
          width: 3,
        },
        areaStyle: {
          opacity: 0.3,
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

export default OrdersTrendChart;