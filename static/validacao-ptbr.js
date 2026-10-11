// Traduz as mensagens de validação dos formulários do ParkingControl.
document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('input, select, textarea').forEach((campo) => {
    campo.addEventListener('invalid', () => {
      // Erros de campos obrigatórios aparecem no idioma do sistema,
      // independentemente do idioma do navegador.
      if (campo.validity.valueMissing) {
        campo.setCustomValidity('Por favor, preencha este campo.');
      }
    });

    const limparMensagem = () => campo.setCustomValidity('');
    campo.addEventListener('input', limparMensagem);
    campo.addEventListener('change', limparMensagem);
  });
});
