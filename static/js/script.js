document.addEventListener('DOMContentLoaded', () => {
    const buttons = document.querySelectorAll('.product-choice');
    const list = document.querySelector('#cart-items');
    const subtotalEl = document.querySelector('#cart-subtotal');
    const taxEl = document.querySelector('#cart-tax');
    const totalEl = document.querySelector('#cart-total');
    const dataEl = document.querySelector('#cart-data');
    const paymentInput = document.querySelector('#payment');
    const paymentMethodRadios = document.querySelectorAll('input[name="metode_pembayaran"]');
    const qrisInfo = document.querySelector('#qris-info');
    const categoryBar = document.querySelector('#kasir-category-bar');
    const categoryPills = document.querySelectorAll('.category-pill');
    const productItems = document.querySelectorAll('.kasir-product-item');
    const visibleCountEl = document.querySelector('#visible-product-count');
    const emptyCategoryState = document.querySelector('#empty-category-state');

    // Filter kategori di halaman Kasir (berjalan walau produk kosong)
    if (categoryPills.length) {
        categoryPills.forEach(pill => {
            pill.addEventListener('click', () => {
                const selected = pill.dataset.categoryFilter;
                const isServerFiltered = categoryBar && categoryBar.dataset.serverFiltered === 'true';

                if (isServerFiltered) {
                    window.location.href = selected === 'all' ? '/kasir' : `/kasir?kategori=${encodeURIComponent(selected)}`;
                    return;
                }

                categoryPills.forEach(p => p.classList.remove('active'));
                pill.classList.add('active');

                let visibleCount = 0;
                productItems.forEach(item => {
                    const match = selected === 'all' || item.dataset.category === selected;
                    item.classList.toggle('d-none', !match);
                    if (match) visibleCount++;
                });

                if (visibleCountEl) {
                    visibleCountEl.textContent = visibleCount;
                }
                if (emptyCategoryState) {
                    emptyCategoryState.classList.toggle('d-none', visibleCount > 0 || !productItems.length);
                }
            });
        });
    }

    if (!buttons.length) return;

    const cart = {};
    let currentTotal = 0;
    const money = n => 'Rp' + Number(n).toLocaleString('id-ID');

    function getSelectedMethod() {
        const checked = document.querySelector('input[name="metode_pembayaran"]:checked');
        return checked ? checked.value : 'Cash';
    }

    function syncPaymentMethod() {
        if (!paymentInput) return;
        const isQris = getSelectedMethod() === 'QRIS';
        if (qrisInfo) {
            qrisInfo.classList.toggle('d-none', !isQris);
        }
        if (isQris) {
            paymentInput.value = currentTotal > 0 ? currentTotal : '';
            paymentInput.readOnly = true;
            paymentInput.classList.add('bg-light');
        } else {
            paymentInput.readOnly = false;
            paymentInput.classList.remove('bg-light');
        }
    }

    function draw() {
        list.innerHTML = '';
        let subtotal = 0;
        let taxableSubtotal = 0;
        Object.values(cart).forEach(i => {
            const lineSubtotal = i.price * i.qty;
            subtotal += lineSubtotal;
            if (i.taxable) {
                taxableSubtotal += lineSubtotal;
            }
            const row = document.createElement('div');
            row.className = 'cart-line d-flex justify-content-between align-items-center';
            const taxLabel = i.taxable ? ' · +Pajak 10%' : '';
            row.innerHTML = `<span>${i.name}<small class="d-block text-muted">${money(i.price)} × ${i.qty}${taxLabel}</small></span><button type="button" class="btn btn-sm btn-outline-danger" data-remove="${i.id}">×</button>`;
            list.append(row);
        });

        if (!Object.keys(cart).length) {
            list.innerHTML = '<p class="text-muted">Belum ada produk.</p>';
        }

        const tax = Math.round(taxableSubtotal * 0.10);
        const total = subtotal + tax;
        currentTotal = total;

        if (subtotalEl) subtotalEl.textContent = money(subtotal);
        if (taxEl) taxEl.textContent = money(tax);
        totalEl.textContent = money(total);
        dataEl.value = Object.values(cart).map(i => `${i.id}:${i.qty}`).join(',');
        syncPaymentMethod();
    }

    buttons.forEach(b => {
        b.addEventListener('click', () => {
            const id = b.dataset.id;
            if (!cart[id]) {
                cart[id] = {
                    id,
                    name: b.dataset.name,
                    price: Number(b.dataset.price),
                    qty: 0,
                    stock: Number(b.dataset.stock),
                    taxable: b.dataset.taxable === '1'
                };
            }
            if (cart[id].qty < cart[id].stock) {
                cart[id].qty++;
            }
            draw();
        });
    });

    list.addEventListener('click', e => {
        const id = e.target.dataset.remove;
        if (id) {
            delete cart[id];
            draw();
        }
    });

    paymentMethodRadios.forEach(radio => {
        radio.addEventListener('change', () => {
            if (getSelectedMethod() === 'Cash' && paymentInput) {
                paymentInput.value = '';
                paymentInput.focus();
            }
            syncPaymentMethod();
        });
    });

    const checkoutForm = document.querySelector('#checkout-form');
    if (checkoutForm) {
        checkoutForm.addEventListener('submit', e => {
            if (!Object.keys(cart).length) {
                e.preventDefault();
                alert('Keranjang masih kosong.');
                return;
            }
            if (getSelectedMethod() === 'QRIS' && paymentInput) {
                paymentInput.value = currentTotal;
            }
        });
    }

    draw();
});
