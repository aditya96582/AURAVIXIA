import {
  WebSocketGateway,
  WebSocketServer,
  SubscribeMessage,
  MessageBody,
  ConnectedSocket,
  OnGatewayConnection,
  OnGatewayDisconnect,
} from '@nestjs/websockets';
import { Server, Socket } from 'socket.io';
import { UseGuards } from '@nestjs/common';
import { JwtService } from '@nestjs/jwt';
import { Logger } from '@nestjs/common';

@WebSocketGateway({
  cors: {
    origin: '*',
    methods: ['GET', 'POST'],
  },
  namespace: '/vitals',
})
export class VitalsGateway implements OnGatewayConnection, OnGatewayDisconnect {
  @WebSocketServer()
  server: Server;

  private readonly logger = new Logger(VitalsGateway.name);
  private connectedClients = new Map<string, { socket: Socket; userId: string }>();

  constructor(private jwtService: JwtService) {}

  async handleConnection(client: Socket) {
    try {
      const token = client.handshake.auth.token;
      if (!token) {
        client.disconnect();
        return;
      }

      const payload = this.jwtService.verify(token);
      const userId = payload.sub;

      this.connectedClients.set(client.id, { socket: client, userId });
      client.join(`user_${userId}`);

      this.logger.log(`Client ${client.id} connected for user ${userId}`);
    } catch (error) {
      this.logger.error('Connection error:', error);
      client.disconnect();
    }
  }

  handleDisconnect(client: Socket) {
    const clientInfo = this.connectedClients.get(client.id);
    if (clientInfo) {
      this.logger.log(`Client ${client.id} disconnected for user ${clientInfo.userId}`);
      this.connectedClients.delete(client.id);
    }
  }

  @SubscribeMessage('subscribe_vitals')
  handleSubscribeVitals(
    @MessageBody() data: { userId: string },
    @ConnectedSocket() client: Socket,
  ) {
    client.join(`vitals_${data.userId}`);
    this.logger.log(`Client ${client.id} subscribed to vitals for user ${data.userId}`);
  }

  @SubscribeMessage('unsubscribe_vitals')
  handleUnsubscribeVitals(
    @MessageBody() data: { userId: string },
    @ConnectedSocket() client: Socket,
  ) {
    client.leave(`vitals_${data.userId}`);
    this.logger.log(`Client ${client.id} unsubscribed from vitals for user ${data.userId}`);
  }

  // Method to broadcast vitals data to subscribed clients
  broadcastVitalsData(userId: string, vitalsData: any) {
    this.server.to(`vitals_${userId}`).emit('vitals_data', {
      userId,
      data: vitalsData,
      timestamp: new Date().toISOString(),
    });
  }

  // Method to broadcast anomaly alerts
  broadcastAnomalyAlert(userId: string, anomaly: any) {
    this.server.to(`vitals_${userId}`).emit('anomaly_alert', {
      userId,
      anomaly,
      timestamp: new Date().toISOString(),
    });
  }

  // Method to broadcast therapy updates
  broadcastTherapyUpdate(userId: string, therapyData: any) {
    this.server.to(`user_${userId}`).emit('therapy_update', {
      userId,
      data: therapyData,
      timestamp: new Date().toISOString(),
    });
  }
}