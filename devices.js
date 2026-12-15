// Sends one command to the robot or the smart home and waits for one reply,
// like robot_control/link.py and smart_home/link.py.

export function sendToDevice(url, payload) {
  return new Promise(resolve => {
    if (!url) return resolve({ ok: false, message: "Not sent: not connected yet" });

    let socket;
    try {
      socket = new WebSocket(url);
    } catch {
      return resolve({ ok: false,
        message: "Not sent: the browser blocks this address from a website" });
    }

    let timer = null;
    const finish = result => {
      clearTimeout(timer);
      socket.close();
      resolve(result);
    };
    const unreachable = () => finish({ ok: false, message: "Not reachable" });

    timer = setTimeout(unreachable, 3000);
    socket.onerror = unreachable;
    socket.onopen = () => socket.send(JSON.stringify(payload));
    socket.onmessage = event => {
      let reply;
      try {
        reply = JSON.parse(event.data);
      } catch {
        return unreachable();
      }
      finish({ ok: reply?.ok === true, reply,
        message: reply?.ok === true ? "Done" : "The device refused this command" });
    };
  });
}
