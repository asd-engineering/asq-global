const WebSocket = require('ws');

const wsAuth = accountId => {
    const socketUri = `ws://localhost:8000/ws/${accountId}/`;
    const socket = new WebSocket(socketUri);
    socket.addEventListener('open', () => {
        console.log('Waiting for token validation.');
    });
    socket.addEventListener('message', async ({
        data
    }) => {
        const response = JSON.parse(data);
        if (response.event === 'authorization') {
            const {
                data: userData
            } = response;
            socket.close();
            return;
        }
        if (response.event === 'verification') {
            socket.close();
            return;
        }
        console.log('Unknown event received through websocket.', response);
    });
    socket.onerror = error => {
        console.log('ERROR', error);
    };
    socket.onclose = error => {
        console.log('SOCKET CONNECTION CLOSED', error);
    };
};

wsAuth(10)