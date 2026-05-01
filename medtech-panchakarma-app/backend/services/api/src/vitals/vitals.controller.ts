import {
  Controller,
  Post,
  Get,
  Body,
  Query,
  UseGuards,
  Request,
  Param,
} from '@nestjs/common';
import { ApiTags, ApiOperation, ApiResponse, ApiBearerAuth } from '@nestjs/swagger';
import { VitalsService } from './vitals.service';
import { JwtAuthGuard } from '../auth/guards/jwt-auth.guard';
import { CreateVitalsDto, VitalsQueryDto } from './dto/vitals.dto';

@ApiTags('Vitals')
@Controller('vitals')
@UseGuards(JwtAuthGuard)
@ApiBearerAuth()
export class VitalsController {
  constructor(private readonly vitalsService: VitalsService) {}

  @Post('ingest')
  @ApiOperation({ summary: 'Ingest vitals data from device' })
  @ApiResponse({ status: 201, description: 'Vitals data ingested successfully' })
  async ingestVitals(@Request() req, @Body() vitalsDto: CreateVitalsDto) {
    return this.vitalsService.ingestVitals(req.user.id, vitalsDto);
  }

  @Post('batch')
  @ApiOperation({ summary: 'Batch ingest vitals data' })
  @ApiResponse({ status: 201, description: 'Batch vitals data ingested successfully' })
  async batchIngestVitals(@Request() req, @Body() vitalsData: CreateVitalsDto[]) {
    return this.vitalsService.batchIngestVitals(req.user.id, vitalsData);
  }

  @Get('latest')
  @ApiOperation({ summary: 'Get latest vitals data' })
  @ApiResponse({ status: 200, description: 'Latest vitals retrieved successfully' })
  async getLatestVitals(@Request() req) {
    return this.vitalsService.getLatestVitals(req.user.id);
  }

  @Get('history')
  @ApiOperation({ summary: 'Get vitals history' })
  @ApiResponse({ status: 200, description: 'Vitals history retrieved successfully' })
  async getVitalsHistory(@Request() req, @Query() query: VitalsQueryDto) {
    return this.vitalsService.getVitalsHistory(req.user.id, query);
  }

  @Get('analytics/:period')
  @ApiOperation({ summary: 'Get vitals analytics' })
  @ApiResponse({ status: 200, description: 'Vitals analytics retrieved successfully' })
  async getVitalsAnalytics(
    @Request() req,
    @Param('period') period: 'day' | 'week' | 'month'
  ) {
    return this.vitalsService.getVitalsAnalytics(req.user.id, period);
  }

  @Get('anomalies')
  @ApiOperation({ summary: 'Get detected anomalies' })
  @ApiResponse({ status: 200, description: 'Anomalies retrieved successfully' })
  async getAnomalies(@Request() req, @Query() query: VitalsQueryDto) {
    return this.vitalsService.getAnomalies(req.user.id, query);
  }
}