import { Menu } from "@base-ui/react/menu"
import { cn } from "@/lib/utils"

/** A small menu on Base UI's Menu: a trigger button, and items that run an action. */
const DropdownMenu = Menu.Root

function DropdownMenuTrigger(props: Menu.Trigger.Props) {
  return <Menu.Trigger data-slot="dropdown-menu-trigger" {...props} />
}

function DropdownMenuContent({ className, align = "start", sideOffset = 4, children, ...props }: Menu.Popup.Props & Pick<Menu.Positioner.Props, "align" | "sideOffset">) {
  return (
    <Menu.Portal>
      <Menu.Positioner align={align} sideOffset={sideOffset} className="z-50">
        <Menu.Popup data-slot="dropdown-menu-content"
          className={cn("min-w-48 border border-input bg-popover p-1 text-popover-foreground shadow-md outline-none", className)} {...props}>
          {children}
        </Menu.Popup>
      </Menu.Positioner>
    </Menu.Portal>
  )
}

function DropdownMenuItem({ className, ...props }: Menu.Item.Props) {
  return (
    <Menu.Item data-slot="dropdown-menu-item"
      className={cn("flex cursor-default select-none items-center gap-2 px-2 py-1.5 text-sm outline-none data-[highlighted]:bg-accent data-[highlighted]:text-accent-foreground data-[disabled]:pointer-events-none data-[disabled]:opacity-50 [&_svg]:size-4 [&_svg]:shrink-0", className)}
      {...props} />
  )
}

export { DropdownMenu, DropdownMenuTrigger, DropdownMenuContent, DropdownMenuItem }
