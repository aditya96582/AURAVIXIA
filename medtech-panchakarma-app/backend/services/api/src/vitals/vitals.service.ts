import { Injectable } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository, Between } from 'typeorm';
import { VitalsData } from './vitals.entity';
import { CreateVitalsDto, VitalsQueryDto } from './dto/vitals.dto';

@Injectable()
export class VitalsService {
  constructor(
    @InjectRepository(VitalsData)
    private vitalsRepository: Repository<VitalsData>,
  ) {}

  async ingestVitals(userId: string, vitalsDto: CreateVitalsDto) {
    const vitals = this.vitalsRepository.create({
      ...vitalsDto,
      userId,
      timestamp: new Date(),
    });

    return await this.vitalsRepository.save(vitals);
  }

  async batchIngestVitals(userId: string, vitalsData: CreateVitalsDto[]) {
    const vitals = vitalsData.map(data => 
      this.vitalsRepository.create({
        ...data,
        userId,
        timestamp: new Date(),
      })
    );

    return await this.vitalsRepository.save(vitals);
  }

  async getLatestVitals(userId: string) {
    return await this.vitalsRepository.findOne({
      where: { userId },
      order: { timestamp: 'DESC' },
    });
  }

  async getVitalsHistory(userId: string, query: VitalsQueryDto) {
    const { startDate, endDate, limit = 100 } = query;
    
    const whereCondition: any = { userId };
    
    if (startDate && endDate) {
      whereCondition.timestamp = Between(new Date(startDate), new Date(endDate));
    }

    return await this.vitalsRepository.find({
      where: whereCondition,
      order: { timestamp: 'DESC' },
      take: limit,
    });
  }

  async getVitalsAnalytics(userId: string, period: 'day' | 'week' | 'month') {
    const now = new Date();
    let startDate: Date;

    switch (period) {
      case 'day':
        startDate = new Date(now.getTime() - 24 * 60 * 60 * 1000);
        break;
      case 'week':
        startDate = new Date(now.getTime() - 7 * 24 * 60 * 60 * 1000);
        break;
      case 'month':
        startDate = new Date(now.getTime() - 30 * 24 * 60 * 60 * 1000);
        break;
    }

    const vitals = await this.vitalsRepository.find({
      where: {
        userId,
        timestamp: Between(startDate, now),
      },
      order: { timestamp: 'ASC' },
    });

    // Calculate analytics
    const heartRates = vitals.map(v => v.heartRate).filter(hr => hr > 0);
    const spo2Values = vitals.map(v => v.spo2).filter(spo2 => spo2 > 0);

    return {
      period,
      totalReadings: vitals.length,
      heartRate: {
        avg: heartRates.length > 0 ? Math.round(heartRates.reduce((a, b) => a + b, 0) / heartRates.length) : 0,
        min: heartRates.length > 0 ? Math.min(...heartRates) : 0,
        max: heartRates.length > 0 ? Math.max(...heartRates) : 0,
      },
      spo2: {
        avg: spo2Values.length > 0 ? Math.round(spo2Values.reduce((a, b) => a + b, 0) / spo2Values.length) : 0,
        min: spo2Values.length > 0 ? Math.min(...spo2Values) : 0,
        max: spo2Values.length > 0 ? Math.max(...spo2Values) : 0,
      },
    };
  }

  async getAnomalies(userId: string, query: VitalsQueryDto) {
    const { startDate, endDate, limit = 50 } = query;
    
    const whereCondition: any = { userId };
    
    if (startDate && endDate) {
      whereCondition.timestamp = Between(new Date(startDate), new Date(endDate));
    }

    // Find anomalous readings (simplified logic)
    const vitals = await this.vitalsRepository.find({
      where: whereCondition,
      order: { timestamp: 'DESC' },
      take: limit * 2, // Get more data to analyze
    });

    const anomalies = vitals.filter(vital => {
      return (
        vital.heartRate < 50 || vital.heartRate > 120 ||
        vital.spo2 < 95 ||
        Math.abs(vital.ecgValue) > 2.0
      );
    }).slice(0, limit);

    return anomalies.map(vital => ({
      ...vital,
      anomalyType: this.detectAnomalyType(vital),
      severity: this.calculateSeverity(vital),
    }));
  }

  private detectAnomalyType(vital: VitalsData): string {
    if (vital.heartRate < 50) return 'bradycardia';
    if (vital.heartRate > 120) return 'tachycardia';
    if (vital.spo2 < 95) return 'hypoxemia';
    if (Math.abs(vital.ecgValue) > 2.0) return 'ecg_abnormal';
    return 'unknown';
  }

  private calculateSeverity(vital: VitalsData): 'low' | 'medium' | 'high' | 'critical' {
    if (vital.heartRate < 40 || vital.heartRate > 150 || vital.spo2 < 90) {
      return 'critical';
    }
    if (vital.heartRate < 50 || vital.heartRate > 120 || vital.spo2 < 95) {
      return 'high';
    }
    if (Math.abs(vital.ecgValue) > 1.5) {
      return 'medium';
    }
    return 'low';
  }
}