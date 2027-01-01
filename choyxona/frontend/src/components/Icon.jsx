import {
  Armchair,
  ArrowLeft,
  ArrowRight,
  Ban,
  Bell,
  BookOpen,
  CalendarCheck2,
  CalendarDays,
  Check,
  ChefHat,
  CircleDollarSign,
  Clock,
  Coffee,
  CornerDownRight,
  CreditCard,
  Crown,
  DoorOpen,
  Download,
  Flame,
  History,
  Info,
  LayoutDashboard,
  Leaf,
  MapPin,
  Menu,
  MessageSquare,
  Moon,
  Package,
  Pencil,
  Phone,
  Printer,
  ReceiptText,
  RefreshCw,
  RotateCcw,
  Search,
  Settings,
  ShieldCheck,
  ShoppingBag,
  ShoppingCart,
  Soup,
  Sparkles,
  Star,
  Sun,
  Trash2,
  TrendingUp,
  TriangleAlert,
  Users,
  Utensils,
  Wallet,
  X,
} from 'lucide-react';

const ICONS = {
  armchair: Armchair,
  arrowLeft: ArrowLeft,
  arrowRight: ArrowRight,
  ban: Ban,
  bell: Bell,
  book: BookOpen,
  calendarCheck: CalendarCheck2,
  calendar: CalendarDays,
  check: Check,
  chefHat: ChefHat,
  coins: CircleDollarSign,
  clock: Clock,
  coffee: Coffee,
  cornerDownRight: CornerDownRight,
  creditCard: CreditCard,
  crown: Crown,
  doorOpen: DoorOpen,
  download: Download,
  flame: Flame,
  history: History,
  info: Info,
  dashboard: LayoutDashboard,
  leaf: Leaf,
  map: MapPin,
  menu: Menu,
  message: MessageSquare,
  moon: Moon,
  package: Package,
  pencil: Pencil,
  phone: Phone,
  printer: Printer,
  receipt: ReceiptText,
  refresh: RefreshCw,
  refund: RotateCcw,
  search: Search,
  settings: Settings,
  shield: ShieldCheck,
  takeaway: ShoppingBag,
  cart: ShoppingCart,
  soup: Soup,
  sparkles: Sparkles,
  star: Star,
  sun: Sun,
  trash: Trash2,
  trendingUp: TrendingUp,
  warning: TriangleAlert,
  users: Users,
  utensils: Utensils,
  wallet: Wallet,
  x: X,
};

export default function Icon({ name, className = 'h-4 w-4', strokeWidth = 1.9, ...rest }) {
  const Component = ICONS[name];
  if (!Component) return null;
  return <Component className={className} strokeWidth={strokeWidth} aria-hidden="true" {...rest} />;
}

/** Five star icons; filled stars are amber, the rest are muted. */
export function Stars({ value = 0, className = 'h-4 w-4' }) {
  const rounded = Math.max(0, Math.min(5, Math.round(Number(value) || 0)));
  return (
    <span className="inline-flex items-center gap-0.5" role="img" aria-label={`${Number(value).toFixed(1)} / 5`}>
      {[1, 2, 3, 4, 5].map((index) => (
        <Star
          key={index}
          className={`${className} ${index <= rounded ? 'fill-amber-400 text-amber-400' : 'text-stone-300 dark:text-stone-600'}`}
          strokeWidth={1.6}
          aria-hidden="true"
        />
      ))}
    </span>
  );
}
