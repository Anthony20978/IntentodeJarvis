# Funciones de activación

## 1. ReLU (Rectified Linear Unit)

$$
f(x) = \max(0, x)
$$

## 2. Sigmoid

$$
f(x) = \frac{1}{1 + e^{-x}}
$$

## 3. Tanh (Tangente hiperbólica)

$$
f(x) = \tanh(x) = \frac{e^x - e^{-x}}{e^x + e^{-x}}
$$

## 4. GELU (Gaussian Error Linear Unit)

$$
f(x) = x\Phi(x)
$$

Donde $\Phi(x)$ es la función de distribución acumulada de una distribución normal estándar.

### Aproximación de GELU

$$
f(x) \approx \frac{x}{2}
\left[
1 + \tanh\left(
\sqrt{\frac{2}{\pi}}
\left(x + 0.044715x^3\right)
\right)
\right]
$$