import {motion, type MotionProps} from 'framer-motion';
export default function Reveal({children,...props}:{children:React.ReactNode}&MotionProps){return <motion.div initial={{opacity:0,y:24}} whileInView={{opacity:1,y:0}} viewport={{once:true,amount:.15}} transition={{duration:.55,ease:'easeOut'}} {...props}>{children}</motion.div>}
