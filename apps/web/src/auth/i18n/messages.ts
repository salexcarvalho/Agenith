export const authMessages = {
  'en-US': {
    registerTitle: 'Create your account',
    registerEmailLabel: 'Email',
    registerPasswordLabel: 'Password',
    registerSubmit: 'Register',
    registerSuccess: 'Check your email to verify your account.',
    verifyTitle: 'Verify your email',
    verifySubmit: 'Verify',
    verifySuccess: 'Your account is verified. You can log in now.',
    loginTitle: 'Log in',
    loginSubmit: 'Log in',
    logoutSubmit: 'Log out',
    forgotPasswordLink: 'Forgot your password?',
    forgotPasswordTitle: 'Reset your password',
    forgotPasswordSubmit: 'Send reset link',
    forgotPasswordSuccess: 'If that email is registered, a reset link was sent.',
    resetPasswordTitle: 'Set a new password',
    resetPasswordSubmit: 'Set new password',
    resetPasswordSuccess: 'Your password has been updated.',
    sessionsTitle: 'Active sessions',
    sessionsCurrent: 'This device',
    sessionsRevoke: 'Revoke',
    errorInvalidCredentials: 'Incorrect email or password.',
    errorEmailNotVerified: 'Please verify your email before logging in.',
    errorTokenInvalid: 'This link is invalid or has expired.',
    errorPasswordPolicy: 'Password must be at least 8 characters and include uppercase, lowercase, a number, and a symbol.',
    errorRateLimited: 'Too many attempts. Please try again later.',
    errorGeneric: 'Something went wrong. Please try again.',
  },
  'pt-BR': {
    registerTitle: 'Crie sua conta',
    registerEmailLabel: 'E-mail',
    registerPasswordLabel: 'Senha',
    registerSubmit: 'Cadastrar',
    registerSuccess: 'Verifique seu e-mail para confirmar a conta.',
    verifyTitle: 'Verifique seu e-mail',
    verifySubmit: 'Verificar',
    verifySuccess: 'Sua conta foi verificada. Você já pode entrar.',
    loginTitle: 'Entrar',
    loginSubmit: 'Entrar',
    logoutSubmit: 'Sair',
    forgotPasswordLink: 'Esqueceu sua senha?',
    forgotPasswordTitle: 'Redefinir sua senha',
    forgotPasswordSubmit: 'Enviar link de redefinição',
    forgotPasswordSuccess: 'Se esse e-mail estiver cadastrado, um link de redefinição foi enviado.',
    resetPasswordTitle: 'Defina uma nova senha',
    resetPasswordSubmit: 'Definir nova senha',
    resetPasswordSuccess: 'Sua senha foi atualizada.',
    sessionsTitle: 'Sessões ativas',
    sessionsCurrent: 'Este dispositivo',
    sessionsRevoke: 'Revogar',
    errorInvalidCredentials: 'E-mail ou senha incorretos.',
    errorEmailNotVerified: 'Verifique seu e-mail antes de entrar.',
    errorTokenInvalid: 'Este link é inválido ou expirou.',
    errorPasswordPolicy: 'A senha deve ter ao menos 8 caracteres e incluir maiúscula, minúscula, número e símbolo.',
    errorRateLimited: 'Muitas tentativas. Tente novamente mais tarde.',
    errorGeneric: 'Algo deu errado. Tente novamente.',
  },
} as const;

export type AuthLocale = keyof typeof authMessages;
export type AuthMessages = (typeof authMessages)[AuthLocale];

export function authErrorMessageKey(code: string): keyof AuthMessages {
  switch (code) {
    case 'invalid_credentials':
      return 'errorInvalidCredentials';
    case 'email_not_verified':
      return 'errorEmailNotVerified';
    case 'token_invalid':
      return 'errorTokenInvalid';
    case 'password_policy_violation':
      return 'errorPasswordPolicy';
    case 'rate_limited':
      return 'errorRateLimited';
    default:
      return 'errorGeneric';
  }
}
