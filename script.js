// script.js - Interagit avec l'API pour afficher les résultats sur la page HTML

// Charger les options au chargement de la page
document.addEventListener('DOMContentLoaded', function() {
    fetch('http://localhost:8000/options')
        .then(response => response.json())
        .then(data => {
            remplirSelect('ue', data.ue);
            remplirSelect('semestre', data.semestre);
            remplirSelect('annee', data.annee);
            remplirSelect('cohorte', data.cohorte);
        })
        .catch(error => console.error('Erreur lors du chargement des options:', error));
});

function remplirSelect(id, options) {
    const select = document.getElementById(id);
    options.forEach(option => {
        const opt = document.createElement('option');
        opt.value = option;
        opt.textContent = option;
        select.appendChild(opt);
    });
}

document.getElementById('analyseForm').addEventListener('submit', function(event) {
    event.preventDefault();

    const endpoint = document.getElementById('endpoint').value;
    const ue = document.getElementById('ue').value;
    const semestre = document.getElementById('semestre').value;
    const annee = document.getElementById('annee').value;
    const cohorte = document.getElementById('cohorte').value;

    const routes = {
        "analyse-ue": "analyse-ue",
        "analyse-semestre": "analyse-semestre",
        "analyse-annee": "analyse-annee",
        "analyse-cohorte": "analyse-cohorte"
    };


    // Construire l'URL de l'API
    //let url = `http://localhost:8000/${encodeURIComponent(endpoint)}`;
    const apiRoute = routes[endpoint.toLowerCase()];
    if (!apiRoute) {
        alert("Endpoint invalide");
        return;
    }

    let url = `http://localhost:8000/${apiRoute}`;

    const params = new URLSearchParams();

    if (ue) params.append('ue', ue);
    if (semestre) params.append('semestre', semestre);
    if (annee) params.append('annee', annee);
    if (cohorte) params.append('cohorte', cohorte);

    if (params.toString()) {
        url += '?' + params.toString();
    }

    // Appeler l'API
    fetch(url)
        .then(response => {
            if (!response.ok) {
                throw new Error('Erreur réseau: ' + response.status);
            }
            return response.json();
        })
        .then(data => {
            console.log('Données reçues:', data);
            afficherResultats(data, endpoint);
        })
        .catch(error => {
            document.getElementById('results').innerHTML = `<div class="result error">Erreur: ${error.message}</div>`;
        });
});

function afficherResultats(data, endpoint) {
    console.log('Affichage des résultats pour:', endpoint);
    console.log('Data:', data);
    let html = '<div class="result"><h2>Résultats de l\'Analyse</h2>';

    // Afficher les indicateurs communs
    html += '<h3>Indicateurs Statistiques</h3>';
    html += `<p><strong>Moyenne:</strong> ${data.moyenne !== null ? data.moyenne.toFixed(2) : 'N/A'}</p>`;
    html += `<p><strong>Médiane:</strong> ${data.mediane !== null ? data.mediane.toFixed(2) : 'N/A'}</p>`;
    html += `<p><strong>Variance:</strong> ${data.variance !== null ? data.variance.toFixed(2) : 'N/A'}</p>`;
    html += `<p><strong>Écart-type:</strong> ${data.ecart_type !== null ? data.ecart_type.toFixed(2) : 'N/A'}</p>`;
    html += `<p><strong>Taux de Réussite:</strong> ${data.taux_reussite !== null ? data.taux_reussite.toFixed(2) + '%' : 'N/A'}</p>`;
    html += `<p><strong>Effectif:</strong> ${data.effectif}</p>`;

    // Afficher les graphiques
    if (data.images && data.images.length > 0) {
        html += '<h3>Graphiques Générés</h3>';
        data.images.forEach(image => {
            html += `<img src="${image}" style="max-width: 100%; height: auto; margin: 10px 0;">`;
        });
    }

    // Afficher top_data et flop_data si présents
    if (data.top_data) {
        html += '<h3>Top UE (Plus de Réussites)</h3><ul>';
        Object.entries(data.top_data).forEach(([ue, count]) => {
            html += `<li>${ue}: ${count} réussites</li>`;
        });
        html += '</ul>';
    }

    if (data.flop_data) {
        html += '<h3>UE les Plus Difficiles (Moins d\'Échecs)</h3><ul>';
        Object.entries(data.flop_data).forEach(([ue, count]) => {
            html += `<li>${ue}: ${count} échecs</li>`;
        });
        html += '</ul>';
    }

    html += '</div>';

    document.getElementById('results').innerHTML = html;
    console.log('HTML inséré:', html);
}