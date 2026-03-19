// 示例JavaScript代码，用于处理表格数据和分页
const data = [
    // 这里可以添加你的数据
];

function renderTable(data) {
    const tbody = document.querySelector('tbody');
    tbody.innerHTML = '';


    data.forEach(item => {
        const row = document.createElement('tr');
        ['code', 'date', 'do_price', 'buy_sell', 'profit', 'rate_code', 'creation_date'].forEach((key, index) => {
            const cell = document.createElement('td');
            cell.textContent = item[index];
            row.appendChild(cell);
        });
        tbody.appendChild(row);
    });
}

// 示例数据渲染
renderTable(data);

// 分页逻辑

function queryData() {
    // 获取查询条件
    const date = document.getElementById('date').value;
    const rate_code = document.getElementById('rate_code').value;
    const code = document.getElementById('code').value;

    // 发送 AJAX 请求到后端
    fetch(`/fund/done/query?date=${date}&rate_code=${rate_code}&code=${code}`)
        .then(response => response.json())
        .then(data => {
            renderTable(data);
        })
        .catch(error => console.error('Error:', error));
}

function resetForm() {
    document.getElementById('date').value = '';
    document.getElementById('rate_code').value = '';
    document.getElementById('code').value = '';
     // 调用 queryData 函数以重新加载默认数据
    queryData();
}

function filterData(data, date, rate_code, code) {
    // 根据查询条件进行模糊匹配
    return data.filter(item => {
        const itemDate = new Date(item['date']);
        const itemCode = item['code'];
        const itemRateCode = item['rate_code'];

        const dateMatch = !date || itemDate.toISOString().split('T')[0].includes(date);
        const codeMatch = !code || itemCode.includes(code);
        const rateCodeMatch = !rate_code || itemRateCode.includes(rate_code);

        return dateMatch && codeMatch && rateCodeMatch;
    });
}

// 显示对应的内容
function showContent(sectionId) {
    // 隐藏所有内容区域
    const sections = document.querySelectorAll('.content-section');
    sections.forEach(section => {
        section.classList.remove('active');
    });

    // 显示选中的内容区域
    const selectedSection = document.getElementById(sectionId);
    if (selectedSection) {
        selectedSection.classList.add('active');
    }

    // 如果显示的是 fund 内容区域，则默认查询所有数据
    if (sectionId === 'funddone') {
        queryData();
    }
}

// 展开和收起功能
function toggleDropdown(id) {
    const dropdown = document.getElementById(id);
    if (dropdown.style.display === 'block') {
        dropdown.style.display = 'none';
    } else {
        dropdown.style.display = 'block';
    }
}

// 修改stock.js中的toggle函数
function toggleMenu(link) {
    const parent = link.closest('.sidebar-dropdown');
    const dropdown = parent.querySelector('.dropdown-content');
    const icon = link.querySelector('i');

    // 关闭其他打开的菜单
    document.querySelectorAll('.dropdown-content.show').forEach(openDropdown => {
        if (openDropdown !== dropdown) {
            openDropdown.classList.remove('show');
            openDropdown.previousElementSibling.querySelector('i').classList.remove('active');
        }
    });

    // 切换当前菜单
    dropdown.classList.toggle('show');
    icon.classList.toggle('active');

    // 点击外部关闭菜单
    if (dropdown.classList.contains('show')) {
        document.addEventListener('click', function closeMenu(e) {
            if (!parent.contains(e.target)) {
                dropdown.classList.remove('show');
                icon.classList.remove('active');
                document.removeEventListener('click', closeMenu);
            }
        });
    }
}
