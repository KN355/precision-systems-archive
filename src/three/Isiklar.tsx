import { Environment, Lightformer } from '@react-three/drei'

// Stüdyo ışığı: ağdan HDR indirmez; ortam haritası yalnız Lightformer panellerinden kurulur.
export function Isiklar({ yogunluk = 1 }: { yogunluk?: number }) {
  return (
    <>
      <ambientLight intensity={0.12 * yogunluk} />
      <directionalLight position={[2.5, 4, 3]} intensity={1.6 * yogunluk} />
      <directionalLight position={[-3, 1.5, -2]} intensity={0.55 * yogunluk} color="#dfe8ff" />
      <Environment resolution={256} frames={1} environmentIntensity={0.9 * yogunluk}>
        <color attach="background" args={['#050505']} />
        <Lightformer form="rect" intensity={3} position={[0, 4, 0]} rotation={[Math.PI / 2, 0, 0]} scale={[8, 4, 1]} />
        <Lightformer form="rect" intensity={2.2} position={[4, 1.5, 2]} rotation={[0, -Math.PI / 3, 0]} scale={[3, 2, 1]} />
        <Lightformer form="rect" intensity={1.4} position={[-4, 1, -2]} rotation={[0, Math.PI / 2.5, 0]} scale={[3, 1.5, 1]} color="#dfe8ff" />
        <Lightformer form="ring" intensity={1.2} position={[0, 1, -5]} scale={3} color="#ffffff" />
        <Lightformer form="rect" intensity={0.12} position={[0, -3, 0]} rotation={[-Math.PI / 2, 0, 0]} scale={[8, 8, 1]} color="#C6F135" />
      </Environment>
    </>
  )
}
