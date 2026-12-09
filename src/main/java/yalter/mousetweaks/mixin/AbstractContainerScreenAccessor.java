package yalter.mousetweaks.mixin;

import net.minecraft.client.gui.components.inventory.SlotGroup;
import net.minecraft.client.gui.components.inventory.SlotWidget;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.world.inventory.ContainerInput;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Accessor;
import org.spongepowered.asm.mixin.gen.Invoker;

import java.util.List;

@Mixin(AbstractContainerScreen.class)
public interface AbstractContainerScreenAccessor {
    @Invoker("getHoveredSlot")
    SlotWidget mousetweaks$invokeGetHoveredSlot();

    @Accessor("slotGroups")
    List<SlotGroup> mousetweaks$getSlotGroups();

    @Invoker("slotClicked")
    void mousetweaks$invokeSlotClicked(SlotWidget widget, int index, int button, ContainerInput containerInput);

    @Accessor("isQuickCrafting")
    boolean mousetweaks$getIsQuickCrafting();

    @Accessor("isQuickCrafting")
    void mousetweaks$setIsQuickCrafting(boolean value);

    @Accessor("quickCraftingButton")
    int mousetweaks$getQuickCraftingButton();

    @Accessor("skipNextRelease")
    void mousetweaks$setSkipNextRelease(boolean value);

    @Accessor("leftPos")
    int mousetweaks$getLeftPos();

    @Accessor("topPos")
    int mousetweaks$getTopPos();
}
