function login() {
    const username = document.getElementById('loginUsername').value;
    const password = document.getElementById('loginPassword').value;
    // 这里可以添加登录逻辑，例如发送请求到服务器验证用户名和密码
    alert(`登录尝试: ${username}, ${password}`);
}

function register() {
    const username = document.getElementById('registerUsername').value;
    const password = document.getElementById('registerPassword').value;
    // 这里可以添加注册逻辑，例如发送请求到服务器注册新用户
    alert(`注册尝试: ${username}, ${password}`);
}