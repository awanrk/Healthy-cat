def combine_cf(cf1, cf2):
    """Rumus kombinasi Certainty Factor"""
    if cf1 >= 0 and cf2 >= 0:
        return cf1 + cf2 * (1 - cf1)
    elif cf1 <= 0 and cf2 <= 0:
        return cf1 + cf2 * (1 + cf1)
    else:
        pembagi = 1 - min(abs(cf1), abs(cf2))
        if pembagi == 0.0:
            return 0.0
        return (cf1 + cf2) / pembagi

def hitung_certainty_factor(gejala_user, daftar_aturan):
    cf_per_penyakit = {}
    
    for aturan in daftar_aturan:
        penyakit = aturan['kode_penyakit']
        gejala = aturan['kode_gejala']
        
        if gejala in gejala_user:
            mb_float = float(aturan['mb']) if aturan['mb'] is not None else 0.0
            md_float = float(aturan['md']) if aturan['md'] is not None else 0.0
            
            cf_pakar = mb_float - md_float
            bobot_user = float(gejala_user[gejala])
            
            if bobot_user == 0.0:
                cf_evidence = -1.0  
            else:
                cf_evidence = bobot_user
                
            cf_tunggal = cf_pakar * cf_evidence
            
            if penyakit not in cf_per_penyakit:
                cf_per_penyakit[penyakit] = []
            cf_per_penyakit[penyakit].append(cf_tunggal)
            
    hasil_akhir = []
    for penyakit, list_cf in cf_per_penyakit.items():
        if not list_cf: continue
        
        cf_gabungan = list_cf[0]
        if len(list_cf) > 1:
            for i in range(1, len(list_cf)):
                cf_gabungan = combine_cf(cf_gabungan, list_cf[i])
                
        # Persentase tidak boleh minus. Jika minus, anggap 0% (tidak terdeteksi)
        persentase = max(0, round(cf_gabungan * 100, 2))
        
        # Kita tetap menyimpan cf_asli (bisa minus) untuk keperluan "Dynamic Sorting"
        hasil_akhir.append({
            'kode_penyakit': penyakit,
            'persentase': persentase,
            'cf_asli': cf_gabungan 
        })
        
    # Urutkan berdasarkan cf_asli (Penyakit yang sering dijawab "Tidak" akan tenggelam ke bawah)
    return sorted(hasil_akhir, key=lambda x: x['cf_asli'], reverse=True)