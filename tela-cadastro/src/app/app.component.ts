import { Component } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterOutlet } from '@angular/router';

@Component({
  selector: 'app-root',
  imports: [CommonModule, RouterOutlet],
  templateUrl: './app.component.html',
  styleUrl: './app.component.scss'
})
export class AppComponent {
  title = 'tela-cadastro';
  showPassword = false;
  showPasswordConfirmation = false;
  errors: Record<string, string> = {};
  statusMessage = '';
  statusType: 'success' | 'error' | 'cancel' | '' = '';

  private readonly registeredCpfs = new Set(['11144477735']);

  togglePassword(): void {
    this.showPassword = !this.showPassword;
  }

  togglePasswordConfirmation(): void {
    this.showPasswordConfirmation = !this.showPasswordConfirmation;
  }

  clearFieldError(field: string): void {
    delete this.errors[field];
  }

  formatCpf(event: Event): void {
    const input = event.target as HTMLInputElement;
    const digits = input.value.replace(/\D/g, '').slice(0, 11);
    input.value = digits
      .replace(/(\d{3})(\d)/, '$1.$2')
      .replace(/(\d{3})(\d)/, '$1.$2')
      .replace(/(\d{3})(\d{1,2})$/, '$1-$2');
  }

  submitForm(event: SubmitEvent): void {
    event.preventDefault();

    const form = event.target as HTMLFormElement;
    const data = new FormData(form);
    const firstName = String(data.get('firstName') ?? '').trim();
    const lastName = String(data.get('lastName') ?? '').trim();
    const email = String(data.get('email') ?? '').trim();
    const age = Number(data.get('age'));
    const cpf = String(data.get('cpf') ?? '').replace(/\D/g, '');
    const password = String(data.get('password') ?? '');
    const passwordConfirmation = String(data.get('passwordConfirmation') ?? '');

    this.errors = {};
    this.statusMessage = '';
    this.statusType = '';

    if (!firstName) {
      this.errors['firstName'] = 'Informe o nome.';
    } else if (!/^\p{L}+([ '-]\p{L}+)*$/u.test(firstName) || firstName.length > 21) {
      this.errors['firstName'] = 'O Nome aceita apenas letras e até 20 caracteres.';
    }

    if (!lastName) {
      this.errors['lastName'] = 'Informe o sobrenome.';
    } else if (!/^\p{L}+([ '-]\p{L}+)*$/u.test(lastName) || lastName.length > 20) {
      this.errors['lastName'] = 'O Sobrenome aceita apenas letras e até 20 caracteres.';
    }

    if (!email) {
      this.errors['email'] = 'Informe o e-mail.';
    } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      this.errors['email'] = 'O e-mail informado é inválido.';
    }

    if (!data.get('age')) {
      this.errors['age'] = 'Informe a idade.';
    } else if (!Number.isInteger(age) || age < 1 || age > 140) {
      this.errors['age'] = 'A idade deve estar entre 1 e 140 anos.';
    }

    if (!cpf) {
      this.errors['cpf'] = 'Informe o CPF.';
    } else if (!this.isValidCpf(cpf)) {
      this.errors['cpf'] = 'O CPF informado é inválido.';
    } else if (this.registeredCpfs.has(cpf)) {
      this.errors['cpf'] = 'Este CPF já está cadastrado.';
    }

    if (!password) {
      this.errors['password'] = 'Informe uma senha.';
    } else if (!/^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[^\w\s]).{8,}$/.test(password)) {
      this.errors['password'] = 'Use 8 caracteres com maiúscula, minúscula, número e caractere especial.';
    }

    if (!passwordConfirmation) {
      this.errors['passwordConfirmation'] = 'Repita a senha.';
    } else if (passwordConfirmation !== password) {
      this.errors['passwordConfirmation'] = 'As senhas não coincidem.';
    }

    if (Object.keys(this.errors).length > 0) {
      this.statusMessage = 'Corrija os campos destacados para concluir o cadastro.';
      this.statusType = 'error';
      return;
    }

    this.registeredCpfs.add(cpf);
    this.statusMessage = 'Cadastro realizado com sucesso.';
    this.statusType = 'success';
  }

  cancelRegistration(form: HTMLFormElement): void {
    form.reset();
    this.errors = {};
    this.statusMessage = 'Cadastro cancelado. Você pode retornar à tela de Login.';
    this.statusType = 'cancel';
  }

  private isValidCpf(cpf: string): boolean {
    if (!/^\d{11}$/.test(cpf) || /^\d{11}$/.test(cpf.replace(/^(\d)\1+$/, '$1'))) {
      return false;
    }

    let sum = 0;
    for (let index = 0; index < 9; index += 1) {
      sum += Number(cpf[index]) * (10 - index);
    }
    let remainder = (sum * 10) % 11;
    if (remainder === 10) remainder = 0;
    if (remainder !== Number(cpf[9])) return false;

    sum = 0;
    for (let index = 0; index < 10; index += 1) {
      sum += Number(cpf[index]) * (11 - index);
    }
    remainder = (sum * 10) % 11;
    if (remainder === 10) remainder = 0;
    return remainder === Number(cpf[10]);
  }
}
