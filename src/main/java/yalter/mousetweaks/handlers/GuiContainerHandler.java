package yalter.mousetweaks.handlers;

import com.mojang.blaze3d.platform.InputConstants;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.components.inventory.SlotGroup;
import net.minecraft.client.gui.components.inventory.SlotWidget;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.client.gui.screens.inventory.CrafterScreen;
import net.minecraft.world.inventory.*;
import yalter.mousetweaks.IGuiScreenHandler;
import yalter.mousetweaks.MouseButton;
import yalter.mousetweaks.api.MouseTweaksDisableWheelTweak;
import yalter.mousetweaks.api.MouseTweaksIgnore;
import yalter.mousetweaks.mixin.AbstractContainerScreenAccessor;

import java.util.List;

public class GuiContainerHandler implements IGuiScreenHandler {
    Minecraft mc;
    private final AbstractContainerScreen screen;
    private final AbstractContainerScreenAccessor screenAccessor;

    public GuiContainerHandler(AbstractContainerScreen screen) {
        this.mc = Minecraft.getInstance();
        this.screen = screen;
        this.screenAccessor = (AbstractContainerScreenAccessor) screen;
    }

    @Override
    public boolean isMouseTweaksDisabled() {
        return screen.getClass().isAnnotationPresent(MouseTweaksIgnore.class);
    }

    @Override
    public boolean isWheelTweakDisabled() {
        return screen.getClass().isAnnotationPresent(MouseTweaksDisableWheelTweak.class);
    }

    @Override
    public List<Slot> getSlots() {
        return screen.getMenu().slots;
    }

    @Override
    public SlotWidget getHoveredSlot() {
        return screenAccessor.mousetweaks$invokeGetHoveredSlot();
    }

    @Override
    public boolean disableRMBDraggingFunctionality() {
        screenAccessor.mousetweaks$setSkipNextRelease(true);

        // The button number comes from AbstractContainerScreen.getContainerClickButton().
        if (screenAccessor.mousetweaks$getIsQuickCrafting() && screenAccessor.mousetweaks$getQuickCraftingButton() == 1) {
            screenAccessor.mousetweaks$setIsQuickCrafting(false);
            return true;
        }

        return false;
    }

    @Override
    public void clickSlot(Slot slot, MouseButton mouseButton, boolean shiftPressed) {
        for (SlotGroup group : screenAccessor.mousetweaks$getSlotGroups()) {
            for (SlotWidget widget : group.children()) {
                if (widget.slot() == slot) {
                    screenAccessor.mousetweaks$invokeSlotClicked(
                            widget, slot.index, mouseButton.getValue(),
                            shiftPressed ? ContainerInput.QUICK_MOVE : ContainerInput.PICKUP);
                    return;
                }
            }
        }
    }

    @Override
    public boolean isCraftingOutput(Slot slot) {
        return (slot instanceof ResultSlot
                || slot instanceof FurnaceResultSlot
                || slot instanceof MerchantResultSlot);
    }

    @Override
    public boolean isIgnored(Slot slot) {
        return false;
    }
    
    @Override
    public boolean isCrafterToggleableSlot(Slot slot) {
        // Check if this is a Crafter screen and the slot can be toggled
        return screen instanceof CrafterScreen && 
               !isCraftingOutput(slot) && 
               !isIgnored(slot);
    }
}
