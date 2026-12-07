/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { menuService } from "@web/webclient/menus/menu_service";
import { user } from "@web/core/user";
import { rpc } from "@web/core/network/rpc";
import { browser } from "@web/core/browser/browser";

/**
 * Company-wise menu visibility.
 *
 * Filters app menus and submenus on the client based on `user.activeCompanies`,
 * and redirects away from any disallowed app (whether hidden by `company_wise_menu`
 * or server-side by `santhigiri_hms`) if the user switches companies while inside it.
 */
patch(menuService, {
    async start(env) {
        const result = await super.start(env);

        let restrictions = {};
        try {
            restrictions = (await rpc("/company_wise_menu/get_restrictions")) || {};
        } catch (error) {
            console.error("company_wise_menu: could not fetch restrictions", error);
            restrictions = {};
        }

        const activeCompanyIds = () => (user.activeCompanies || []).map((c) => c.id);

        const isMenuSelfAllowed = (menuId) => {
            const allowedCompanyIds = restrictions[String(menuId)];
            if (!allowedCompanyIds) {
                return true;
            }
            const active = activeCompanyIds();
            return active.some((cid) => allowedCompanyIds.includes(cid));
        };

        const isAllowed = (menuId) => {
            if (!menuId || menuId === "root") {
                return true;
            }
            const menu = result.getMenu(menuId);
            if (!menu) {
                return false;
            }
            if (!isMenuSelfAllowed(menuId)) {
                return false;
            }
            if (menu.appID && menu.appID !== menuId) {
                return isMenuSelfAllowed(menu.appID);
            }
            return true;
        };

        const originalGetApps = result.getApps.bind(result);
        result.getApps = function () {
            return originalGetApps().filter((app) => app && isAllowed(app.id));
        };

        const originalGetMenuAsTree = result.getMenuAsTree.bind(result);
        result.getMenuAsTree = function (menuID) {
            const tree = originalGetMenuAsTree(menuID);
            if (!tree) {
                return tree;
            }
            if (menuID !== "root" && !isAllowed(menuID)) {
                return { ...tree, childrenTree: [] };
            }
            if (tree.childrenTree) {
                return {
                    ...tree,
                    childrenTree: tree.childrenTree.filter((child) => child && isAllowed(child.id)),
                };
            }
            return tree;
        };

        let redirecting = false;
        const redirectToAllowedApp = () => {
            if (redirecting) {
                return;
            }
            redirecting = true;
            browser.sessionStorage.removeItem("menu_id");
            const allowedApps = result.getApps();
            if (allowedApps.length) {
                Promise.resolve(originalSelectMenu(allowedApps[0])).finally(() => {
                    redirecting = false;
                });
            } else {
                redirecting = false;
            }
        };

        const originalSelectMenu = result.selectMenu.bind(result);
        result.selectMenu = async function (menu) {
            const menuObj = typeof menu === "number" ? result.getMenu(menu) : menu;
            if (!menuObj || !isAllowed(menuObj.id)) {
                redirectToAllowedApp();
                return;
            }
            return originalSelectMenu(menu);
        };

        const originalSetCurrentMenu = result.setCurrentMenu.bind(result);
        result.setCurrentMenu = function (menu) {
            const menuObj = typeof menu === "number" ? result.getMenu(menu) : menu;
            if (!menuObj || !isAllowed(menuObj.id)) {
                redirectToAllowedApp();
                return;
            }
            return originalSetCurrentMenu(menu);
        };

        // If user switched company while on a disallowed app/action URL, redirect immediately
        const storedMenuId = Number(browser.sessionStorage.getItem("menu_id"));
        const actionMatch = window.location.pathname.match(/\/odoo\/action-(\d+)/);
        const urlActionId = actionMatch ? Number(actionMatch[1]) : null;
        const hasVisibleMenuForUrlAction = urlActionId
            ? result.getAll().some((m) => m.actionID === urlActionId && isAllowed(m.id))
            : true;

        if (urlActionId && !hasVisibleMenuForUrlAction) {
            browser.sessionStorage.removeItem("menu_id");
            window.location.replace("/odoo");
            return result;
        }

        if (storedMenuId && !isAllowed(storedMenuId)) {
            browser.sessionStorage.removeItem("menu_id");
            setTimeout(() => redirectToAllowedApp(), 0);
        }

        return result;
    },
});
