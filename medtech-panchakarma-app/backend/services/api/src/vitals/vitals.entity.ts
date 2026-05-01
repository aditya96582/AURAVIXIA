import { Entity, PrimaryGeneratedColumn, Column, CreateDateColumn, Index } from 'typeorm';

@Entity('vitals_data')
@Index(['userId', 'timestamp'])
export class VitalsData {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column('uuid')
  userId: string;

  @Column('int')
  heartRate: number;

  @Column('int')
  spo2: number;

  @Column('float')
  ecgValue: number;

  @Column({ type: 'timestamptz', default: () => 'CURRENT_TIMESTAMP' })
  timestamp: Date;

  @Column({ nullable: true })
  deviceId: string;

  @Column({ nullable: true })
  sequenceNumber: number;

  @CreateDateColumn()
  createdAt: Date;
}