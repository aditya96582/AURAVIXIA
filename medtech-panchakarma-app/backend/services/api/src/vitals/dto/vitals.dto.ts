import { IsNumber, IsOptional, IsString, IsDateString, Min, Max } from 'class-validator';
import { ApiProperty } from '@nestjs/swagger';
import { Type } from 'class-transformer';

export class CreateVitalsDto {
  @ApiProperty({ example: 75, minimum: 30, maximum: 220 })
  @IsNumber()
  @Min(30)
  @Max(220)
  heartRate: number;

  @ApiProperty({ example: 98, minimum: 70, maximum: 100 })
  @IsNumber()
  @Min(70)
  @Max(100)
  spo2: number;

  @ApiProperty({ example: 0.5, minimum: -5.0, maximum: 5.0 })
  @IsNumber()
  @Min(-5.0)
  @Max(5.0)
  ecgValue: number;

  @ApiProperty({ required: false })
  @IsOptional()
  @IsString()
  deviceId?: string;

  @ApiProperty({ required: false })
  @IsOptional()
  @IsNumber()
  sequenceNumber?: number;
}

export class VitalsQueryDto {
  @ApiProperty({ required: false })
  @IsOptional()
  @IsDateString()
  startDate?: string;

  @ApiProperty({ required: false })
  @IsOptional()
  @IsDateString()
  endDate?: string;

  @ApiProperty({ required: false, default: 100 })
  @IsOptional()
  @Type(() => Number)
  @IsNumber()
  @Min(1)
  @Max(1000)
  limit?: number;
}