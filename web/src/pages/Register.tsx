import { useState, useEffect } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { authAPI } from '../services/api'
import { Loader2, Video, Check, X, Eye, EyeOff, Mail } from 'lucide-react'
import { Button } from '../components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card'
import { Input } from '../components/ui/input'
import { cn } from '../lib/utils'

// 邮箱验证正则
const EMAIL_REGEX = /^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$/

// 密码强度检查
function checkPasswordStrength(password: string): {
  score: number
  hasMinLength: boolean
  hasLower: boolean
  hasUpper: boolean
  hasNumber: boolean
} {
  return {
    score: [
      password.length >= 6,
      /[a-z]/.test(password),
      /[A-Z]/.test(password),
      /[0-9]/.test(password),
    ].filter(Boolean).length,
    hasMinLength: password.length >= 6,
    hasLower: /[a-z]/.test(password),
    hasUpper: /[A-Z]/.test(password),
    hasNumber: /[0-9]/.test(password),
  }
}

export default function Register() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [nickname, setNickname] = useState('')
  const [verifyCode, setVerifyCode] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [sendingCode, setSendingCode] = useState(false)
  const [showPassword, setShowPassword] = useState(false)
  const [countdown, setCountdown] = useState(0)
  const navigate = useNavigate()

  // 实时验证状态
  const emailValid = email && EMAIL_REGEX.test(email)
  const passwordStrength = checkPasswordStrength(password)
  const passwordsMatch = password && confirmPassword && password === confirmPassword

  // 倒计时效果
  useEffect(() => {
    if (countdown > 0) {
      const timer = setTimeout(() => setCountdown(countdown - 1), 1000)
      return () => clearTimeout(timer)
    }
  }, [countdown])

  // 发送验证码
  const handleSendCode = async () => {
    if (!emailValid) {
      setError('请先输入有效的邮箱地址')
      return
    }

    setSendingCode(true)
    setError('')

    try {
      await authAPI.sendCode(email, 'register')
      setCountdown(60) // 60秒倒计时
    } catch (err: any) {
      setError(err.response?.data?.detail || '发送验证码失败')
    } finally {
      setSendingCode(false)
    }
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')

    // 前端验证
    if (!EMAIL_REGEX.test(email)) {
      setError('请输入有效的邮箱地址')
      return
    }
    if (!verifyCode) {
      setError('请输入验证码')
      return
    }
    if (password.length < 6) {
      setError('密码至少需要 6 位')
      return
    }
    if (password !== confirmPassword) {
      setError('两次输入的密码不一致')
      return
    }

    setLoading(true)
    try {
      await authAPI.register(email, password, nickname || undefined, verifyCode)
      // 注册成功后自动登录
      await authAPI.login(email, password)
      navigate('/')
    } catch (err: any) {
      setError(err.response?.data?.detail || '注册失败，请重试')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center py-12 px-4 sm:px-6 lg:px-8 bg-muted/30">
      <Card className="w-full max-w-md">
        <CardHeader className="text-center space-y-4">
          <div className="flex justify-center">
            <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-primary">
              <Video className="h-7 w-7 text-primary-foreground" />
            </div>
          </div>
          <div>
            <CardTitle className="text-2xl">创建账号</CardTitle>
            <CardDescription className="mt-2">
              注册剪拼，开始智能剪辑之旅
            </CardDescription>
          </div>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4">
            {error && (
              <div className="p-3 text-sm text-destructive bg-destructive/10 border border-destructive/20 rounded-lg">
                {error}
              </div>
            )}

            {/* 邮箱 */}
            <div className="space-y-2">
              <label htmlFor="email" className="text-sm font-medium">
                邮箱 <span className="text-destructive">*</span>
              </label>
              <div className="relative">
                <Input
                  id="email"
                  type="email"
                  placeholder="your@email.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className={cn(
                    email && (emailValid ? "border-green-500" : "border-destructive")
                  )}
                  required
                />
                {email && (
                  <div className="absolute right-3 top-1/2 -translate-y-1/2">
                    {emailValid ? (
                      <Check className="w-4 h-4 text-green-500" />
                    ) : (
                      <X className="w-4 h-4 text-destructive" />
                    )}
                  </div>
                )}
              </div>
            </div>

            {/* 验证码 */}
            <div className="space-y-2">
              <label htmlFor="verifyCode" className="text-sm font-medium">
                验证码 <span className="text-destructive">*</span>
              </label>
              <div className="flex gap-2">
                <Input
                  id="verifyCode"
                  type="text"
                  placeholder="请输入验证码"
                  value={verifyCode}
                  onChange={(e) => setVerifyCode(e.target.value.replace(/\D/g, '').slice(0, 6))}
                  className="flex-1"
                  maxLength={6}
                  required
                />
                <Button
                  type="button"
                  variant="outline"
                  onClick={handleSendCode}
                  disabled={!emailValid || sendingCode || countdown > 0}
                  className="shrink-0 whitespace-nowrap"
                >
                  {sendingCode ? (
                    <Loader2 className="w-4 h-4 animate-spin" />
                  ) : countdown > 0 ? (
                    `${countdown}s`
                  ) : (
                    <>
                      <Mail className="w-4 h-4 mr-1" />
                      发送验证码
                    </>
                  )}
                </Button>
              </div>
            </div>

            {/* 昵称 */}
            <div className="space-y-2">
              <label htmlFor="nickname" className="text-sm font-medium">
                昵称 <span className="text-muted-foreground text-xs">(可选)</span>
              </label>
              <Input
                id="nickname"
                type="text"
                placeholder="你的昵称"
                value={nickname}
                onChange={(e) => setNickname(e.target.value)}
              />
            </div>

            {/* 密码 */}
            <div className="space-y-2">
              <label htmlFor="password" className="text-sm font-medium">
                密码 <span className="text-destructive">*</span>
              </label>
              <div className="relative">
                <Input
                  id="password"
                  type={showPassword ? "text" : "password"}
                  placeholder="至少 6 位"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="pr-10"
                  required
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
                >
                  {showPassword ? (
                    <EyeOff className="w-4 h-4" />
                  ) : (
                    <Eye className="w-4 h-4" />
                  )}
                </button>
              </div>
              {/* 密码强度指示 */}
              {password && (
                <div className="space-y-2">
                  <div className="flex gap-1">
                    {[1, 2, 3, 4].map((level) => (
                      <div
                        key={level}
                        className={cn(
                          "h-1 flex-1 rounded-full transition-colors",
                          passwordStrength.score >= level
                            ? passwordStrength.score <= 1
                              ? "bg-red-400"
                              : passwordStrength.score <= 2
                                ? "bg-yellow-400"
                                : passwordStrength.score <= 3
                                  ? "bg-green-400"
                                  : "bg-green-500"
                            : "bg-muted"
                        )}
                      />
                    ))}
                  </div>
                  <div className="flex gap-3 text-xs text-muted-foreground">
                    <span className={cn(passwordStrength.hasMinLength && "text-green-500")}>
                      {passwordStrength.hasMinLength ? <Check className="w-3 h-3 inline" /> : <X className="w-3 h-3 inline" />} 6位+
                    </span>
                    <span className={cn(passwordStrength.hasLower && "text-green-500")}>
                      {passwordStrength.hasLower ? <Check className="w-3 h-3 inline" /> : <X className="w-3 h-3 inline" />} 小写
                    </span>
                    <span className={cn(passwordStrength.hasUpper && "text-green-500")}>
                      {passwordStrength.hasUpper ? <Check className="w-3 h-3 inline" /> : <X className="w-3 h-3 inline" />} 大写
                    </span>
                    <span className={cn(passwordStrength.hasNumber && "text-green-500")}>
                      {passwordStrength.hasNumber ? <Check className="w-3 h-3 inline" /> : <X className="w-3 h-3 inline" />} 数字
                    </span>
                  </div>
                </div>
              )}
            </div>

            {/* 确认密码 */}
            <div className="space-y-2">
              <label htmlFor="confirmPassword" className="text-sm font-medium">
                确认密码 <span className="text-destructive">*</span>
              </label>
              <div className="relative">
                <Input
                  id="confirmPassword"
                  type={showPassword ? "text" : "password"}
                  placeholder="请再次输入密码"
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  className={cn(
                    confirmPassword && (passwordsMatch ? "border-green-500" : "border-destructive")
                  )}
                  required
                />
                {confirmPassword && (
                  <div className="absolute right-3 top-1/2 -translate-y-1/2">
                    {passwordsMatch ? (
                      <Check className="w-4 h-4 text-green-500" />
                    ) : (
                      <X className="w-4 h-4 text-destructive" />
                    )}
                  </div>
                )}
              </div>
            </div>

            <Button type="submit" className="w-full" disabled={loading}>
              {loading ? (
                <>
                  <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                  注册中...
                </>
              ) : (
                '注册'
              )}
            </Button>

            <div className="text-center text-sm">
              <span className="text-muted-foreground">已有账号？</span>{' '}
              <Link to="/login" className="text-primary hover:underline font-medium">
                立即登录
              </Link>
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  )
}
